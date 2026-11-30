"""Use an issuer's own signing certificate for a read-only v2 invoice inquiry."""
import base64
from datetime import datetime, timezone, timedelta
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
import json
import os
from pathlib import Path
import re
import sqlite3
from contextlib import closing
from urllib.parse import urlencode

from adapters import iran_invoice_lifecycle as lifecycle
from adapters.iran_invoice_inquiry import (
    SOURCE, URL, UUID, InvoiceInquiry, binding, outcome, select_row, selector, unique_fields,
)
from adapters.submission_status import SubmissionStatusError


HOST = "tp.tax.gov.ir"
BASE = "/requestsmanager/api/v2/"
UTC_STAMP = r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z"
LIVE = re.compile(rf"live\|prod\|([A-Z0-9]{{6}})\|({UUID})\|({UUID})\|({UTC_STAMP})\|({UTC_STAMP})")


def live_reference(reference):
    match = LIVE.fullmatch(reference)
    if not match:
        raise ValueError("Select the fiscal memory, invoice UID, assigned reference and a UTC inquiry window.")
    fiscal, uid, assigned, start, end = match.groups()
    interval = datetime.fromisoformat(end) - datetime.fromisoformat(start)
    if not timedelta() < interval <= timedelta(days=7):
        raise ValueError("Use an invoice inquiry window of at most seven days.")
    return fiscal, uid.lower(), assigned.lower(), start, end


def invoice_binding(reference):
    if lifecycle.is_lifecycle(reference):
        return lifecycle.lifecycle_binding(reference)
    if not reference.startswith("live|"):
        return binding(reference)
    fiscal, uid, assigned, _, _ = live_reference(reference)
    return sha256(f"ir|prod|{fiscal}|{uid}|{assigned}".encode()).hexdigest()


def get_json(path, token=None):
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    conn = HTTPSConnection(HOST, timeout=12)
    try:
        conn.request("GET", BASE + path, headers=headers)
        with conn.getresponse() as response:
            if response.status != 200:
                raise SubmissionStatusError(f"The tax authority returned HTTP {response.status}.")
            raw = response.read(2 * 1024 * 1024 + 1)
            if len(raw) > 2 * 1024 * 1024 or response.headers.get_content_type() != "application/json":
                raise ValueError
            return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_fields)
    except (OSError, HTTPException, RecursionError, ValueError):
        raise SubmissionStatusError("Could not read the Iranian taxpayer API.") from None
    finally:
        conn.close()


def credential_file(name):
    path = Path(os.environ.get(name, "")).expanduser().resolve()
    if not path.is_file() or any((p / ".git").exists() for p in path.parents):
        raise ValueError(f"Set {name} to the operator's private local file outside Git.")
    with path.open("rb") as stream:
        raw = stream.read(65537)
    if len(raw) > 65536:
        raise ValueError("The configured taxpayer credential exceeds the size limit.")
    return raw


def request_token(nonce, fiscal, key, certificate):
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding

    def encode(raw):
        return base64.urlsafe_b64encode(raw).rstrip(b"=")

    def part(obj):
        return encode(json.dumps(obj, separators=(",", ":")).encode())

    header = {"alg": "RS256", "sigT": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
              "crit": ["sigT"], "x5c": [base64.b64encode(certificate.public_bytes(serialization.Encoding.DER)).decode()]}
    message = part(header) + b"." + part({"nonce": nonce, "clientId": fiscal})
    return (message + b"." + encode(key.sign(message, padding.PKCS1v15(), hashes.SHA256()))).decode("ascii")


def issuer_credentials():
    try:
        from cryptography import x509
        from cryptography.exceptions import UnsupportedAlgorithm
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric import rsa
    except ImportError:
        raise ValueError("Install cryptography to sign the v2 read request.") from None
    certificate = credential_file("GOVAPI_IR_REQUEST_CERT_FILE")
    key_data = credential_file("GOVAPI_IR_REQUEST_KEY_FILE")
    password = os.environ.get("GOVAPI_IR_REQUEST_KEY_PASSWORD")
    try:
        cert = x509.load_pem_x509_certificate(certificate)
        key = serialization.load_pem_private_key(key_data, password.encode() if password else None)
    except (TypeError, ValueError, UnsupportedAlgorithm):
        raise ValueError("Could not open the taxpayer's signing certificate and key.") from None
    if (not isinstance(key, rsa.RSAPrivateKey) or key.key_size < 2048
            or not isinstance(cert.public_key(), rsa.RSAPublicKey)
            or cert.public_key().public_numbers() != key.public_key().public_numbers()):
        raise ValueError("Use a matching RSA taxpayer certificate and private key.")
    return key, cert


class TaxpayerInvoices:
    def __init__(self, references, config_dir=None):
        self.saved = None
        self.journal = Path(config_dir) / "govapi-ir-observations.sqlite3" if config_dir else None
        for value in references.values():
            ref = value.strip()
            if lifecycle.is_lifecycle(ref):
                lifecycle.selection(ref)
            elif ref.startswith("live|"):
                live_reference(ref)
            else:
                selector(ref)
            if not ref.startswith("live|") and self.saved is None:
                self.saved = InvoiceInquiry(os.environ.get("GOVAPI_IR_INQUIRY_DIR"))

    def observe(self, reference, state):
        if not reference.startswith("live|") and not lifecycle.is_lifecycle(reference):
            return
        try:
            path = self.journal
            if not path or path.resolve() != path or any((p / ".git").exists() for p in path.parents):
                raise ValueError
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("CREATE TABLE IF NOT EXISTS observations (binding TEXT, state TEXT, PRIMARY KEY(binding, state))")
                db.execute("INSERT OR IGNORE INTO observations VALUES (?, ?)", (invoice_binding(reference), state))
        except (ValueError, sqlite3.Error, OSError):
            raise SubmissionStatusError("Could not retain the confirmed result beside the private Core configuration.") from None

    def confirms_archive(self, reference, state):
        if not reference.startswith("live|") and not lifecycle.is_lifecycle(reference):
            return self.saved.status(reference)["state"] == state
        try:
            path = self.journal
            if not path or path.resolve() != path or not path.is_file():
                return False
            with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
                return db.execute("SELECT 1 FROM observations WHERE binding=? AND state=?",
                                  (invoice_binding(reference), state)).fetchone() is not None
        except (sqlite3.Error, OSError):
            return False

    def status(self, reference):
        if not reference.startswith("live|"):
            if lifecycle.is_lifecycle(reference):
                try:
                    return lifecycle.saved_status(self.saved.root, reference)
                except (ValueError, KeyError, TypeError, OSError, RecursionError):
                    raise SubmissionStatusError("The saved exchange did not confirm the selected invoice lifecycle.") from None
            return self.saved.status(reference)
        lifecycle_read = lifecycle.is_lifecycle(reference)
        if lifecycle_read:
            fiscal, tax_id = lifecycle.selection(reference)
        else:
            fiscal, uid, assigned, start, end = live_reference(reference)
        try:
            credentials = issuer_credentials()
            challenge = get_json("nonce?timeToLive=20")
            nonce = challenge["nonce"]
            if not isinstance(nonce, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,256}", nonce):
                raise ValueError
            token = request_token(nonce, fiscal, *credentials)
            if lifecycle_read:
                rows = get_json("inquiry-invoice-status?" + urlencode({"taxIds": tax_id}), token)
                return lifecycle.read_result(rows, tax_id, "prod", live=True)
            # Use the nine-digit timestamp precision and numeric offset in the published request.
            params = urlencode({"referenceIds": assigned, "start": start[:-1] + ".000000000+00:00",
                                "end": end[:-1] + ".000000000+00:00"})
            rows = get_json("inquiry-by-reference-id?" + params, token)
            row = select_row(rows, uid, assigned)
            state = outcome(row, fiscal, assigned, os.environ.get("GOVAPI_IR_SIGNING_KEY_FILE"))
        except (ValueError, KeyError, TypeError):
            raise SubmissionStatusError("The v2 inquiry did not confirm the selected invoice.") from None
        return {"state": state, "processing_status": row["status"], "source": SOURCE, "source_url": URL,
                "environment": "prod", "environment_source": "provider-endpoint", "retrieval": "live", "events": []}
