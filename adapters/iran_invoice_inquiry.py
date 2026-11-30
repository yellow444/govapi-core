"""Read a taxpayer's retained v2 invoice inquiry and optional submission acknowledgement."""
import base64
from hashlib import sha256
import json
import os
from pathlib import Path
import re

from adapters.ocds_archive import unique_fields
from adapters.submission_status import SubmissionStatusError


SUCCESS = "Tax administration processed the invoice successfully"
FAILED = "Tax administration rejected the invoice during processing"
SOURCE = "Iranian National Tax Administration · invoice processing inquiry"
URL = "https://tp.tax.gov.ir/requestsmanager/api/v2/"
UUID = r"[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}"
DIGEST = r"[a-f0-9]{64}"
REFERENCE = re.compile(
    rf"(specimen|test|prod)\|([A-Za-z0-9][A-Za-z0-9_-]{{0,48}})\|([A-Z0-9]{{6}})\|"
    rf"({UUID})\|({UUID})\|({DIGEST})(?:\|({DIGEST}))?"
)


def selector(reference):
    match = REFERENCE.fullmatch(reference)
    if not match:
        raise ValueError("Select the environment, file, fiscal memory, invoice UID, assigned reference and digest.")
    env, stem, fiscal, uid, assigned, digest, ack_digest = match.groups()
    return env, stem, fiscal, uid.lower(), assigned.lower(), digest, ack_digest


def binding(reference):
    env, _, fiscal, uid, assigned, _, _ = selector(reference)
    return sha256(f"ir|{env}|{fiscal}|{uid}|{assigned}".encode()).hexdigest()


def load_json(directory, filename, digest):
    path = directory / filename
    if path.resolve() != path or not path.is_file():
        raise ValueError
    with path.open("rb") as stream:
        raw = stream.read(2 * 1024 * 1024 + 1)
    if len(raw) > 2 * 1024 * 1024 or sha256(raw).hexdigest() != digest:
        raise ValueError
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_fields)


def select_row(rows, uid, assigned):
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise ValueError
    matches = [row for row in rows if str(row.get("uid", "")).lower() == uid
               or str(row.get("referenceNumber", "")).lower() == assigned]
    if len(matches) != 1:
        raise ValueError
    row = matches[0]
    if str(row.get("uid", "")).lower() != uid or str(row.get("referenceNumber", "")).lower() != assigned:
        raise ValueError
    return row


def segment(value):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", value):
        raise ValueError
    return base64.b64decode(value + "=" * (-len(value) % 4), altchars=b"-_", validate=True)


def verify_receipt(token, assigned, fiscal, key_path):
    if not key_path:
        raise SubmissionStatusError("Set GOVAPI_IR_SIGNING_KEY_FILE to the trusted authority public key for this receipt.")
    try:
        from cryptography.exceptions import InvalidSignature, UnsupportedAlgorithm
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import padding, rsa
    except ImportError:
        raise SubmissionStatusError("Install cryptography to verify the successful invoice receipt.") from None
    header, body, signature = token.split(".")
    protected = json.loads(segment(header), object_pairs_hook=unique_fields)
    claims = json.loads(segment(body), object_pairs_hook=unique_fields)
    if (protected["alg"] != "RS256" or "crit" in protected or protected.get("b64", True) is not True
            or not isinstance(claims, dict) or not isinstance(claims.get("taxId"), str) or not claims["taxId"]
            or not isinstance(claims.get("receivedDate"), str) or not claims["receivedDate"]):
        raise ValueError
    if str(claims.get("referenceNumber", "")).lower() != assigned or claims.get("clientId") != fiscal:
        raise SubmissionStatusError("The success receipt identifies a different invoice reference or sender.")
    with Path(key_path).expanduser().open("rb") as stream:
        pem = stream.read(16385)
    if len(pem) > 16384:
        raise ValueError
    try:
        key = serialization.load_pem_public_key(pem)
    except UnsupportedAlgorithm:
        raise ValueError from None
    if not isinstance(key, rsa.RSAPublicKey) or key.key_size < 2048:
        raise ValueError
    try:
        key.verify(segment(signature), f"{header}.{body}".encode("ascii"), padding.PKCS1v15(), hashes.SHA256())
    except InvalidSignature:
        raise ValueError from None


def outcome(row, fiscal, assigned, key_path):
    if row["fiscalId"] != fiscal or row["packetType"] != "receive_invoice_confirm":
        raise ValueError
    result = row["data"]
    errors = result["error"]
    if (row["status"] == "FAILED" and result["success"] is False and row["sign"] == "" and isinstance(errors, list)
            and any(isinstance(item, dict) and item.get("errorType") == "ERROR" for item in errors)):
        return FAILED
    if row["status"] == "SUCCESS" and result["success"] is True and errors == [] and isinstance(row["sign"], str):
        verify_receipt(row["sign"], assigned, fiscal, key_path)
        return SUCCESS
    raise ValueError


class InvoiceInquiry:
    def __init__(self, directory, signing_key=None):
        if not directory:
            raise ValueError("Set GOVAPI_IR_INQUIRY_DIR to the private directory of retained v2 inquiry responses.")
        self.root = Path(directory).expanduser().resolve()
        if not self.root.is_dir() or any((p / ".git").exists() for p in (self.root, *self.root.parents)):
            raise ValueError("Keep the original Iranian invoice inquiry in a private directory outside Git.")
        self.signing_key = signing_key or os.environ.get("GOVAPI_IR_SIGNING_KEY_FILE")

    def status(self, reference):
        env, stem, fiscal, uid, assigned, digest, ack_digest = selector(reference)
        try:
            rows = load_json(self.root, stem + ".json", digest)
            row = select_row(rows, uid, assigned)
            state = outcome(row, fiscal, assigned, self.signing_key)
            if ack_digest:
                ack = load_json(self.root, stem + ".ack.json", ack_digest)
                item = select_row(ack["result"], uid, assigned)
                if type(ack["timestamp"]) is not int or item["data"] is not None or item["packetType"] is not None:
                    raise ValueError
        except (ValueError, KeyError, TypeError, OSError, RecursionError):
            raise SubmissionStatusError("The saved inquiry did not confirm the selected invoice processing result.") from None
        status = {"state": state, "processing_status": row["status"], "source": SOURCE, "source_url": URL,
                  "environment": env, "environment_source": "operator-declared", "retrieval": "retained", "events": []}
        if ack_digest:
            status["submission_acknowledged"] = True
        return status
