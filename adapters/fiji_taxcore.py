"""Read retained V-SDC receipts from the sandbox named in the operator's setup."""

import base64
from contextlib import closing
from datetime import datetime
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
import json
from pathlib import Path
import re
import ssl
from urllib.parse import quote

from adapters.submission_status import SubmissionStatusError


HOST = "vsdc.sandbox.vms.frcs.org.fj"
LIMIT = 2 * 1024 * 1024
SHARED_HOST = "vsdc.sandbox.taxcore.online"
SHARED_SOURCE = "TaxCore shared vendor sandbox"


def single_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("A sandbox receipt repeated a field.")
    return fields


def receipt_time(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,7})?(?:Z|[+-][0-9]{2}:[0-9]{2})?", value):
        raise ValueError("Expected an ISO V-SDC receipt timestamp.")
    datetime.fromisoformat(value)
    return value


class TaxCoreSandbox:
    def __init__(self, origin, pac, certificate, key, password=None, ca_file=None, *, country="fj", issuer=None):
        if country not in ("fj", "ws", "vu"):
            raise ValueError("Choose a supported V-SDC sandbox profile.")
        self.country = country
        self.host = HOST if country == "fj" else SHARED_HOST
        self.live_origin = bool(origin)
        if (self.live_origin or country == "fj") and origin.lower().rstrip("/") != f"https://{self.host}":
            raise ValueError("Use the selected V-SDC sandbox origin from the certificate.")
        self.issuer = issuer
        if country != "fj" and (not isinstance(issuer, str) or not re.fullmatch(r"[A-Za-z0-9-]{1,40}", issuer)):
            raise ValueError("Use the test taxpayer identifier printed on the original sandbox receipt.")
        self.pac = pac
        if (pac and not re.fullmatch(r"[!-~]+", pac)) or (country == "fj" and not pac):
            raise ValueError("Use the PAC for the selected V-SDC sandbox.")
        # Shared receipt archives can outlive the device key. Only live GET needs TLS credentials.
        self.tls_files = (certificate, key, password, ca_file)
        self.context = self.load_context() if country == "fj" else None

    def load_context(self):
        certificate, key, password, ca_file = self.tls_files
        if not certificate or not key:
            raise ValueError("Configure the V-SDC sandbox POS certificate and key for live reading.")
        checkout = Path(__file__).resolve().parents[1]
        files = [Path(path).resolve() for path in (certificate, key, *([ca_file] if ca_file else []))]
        if any(path.is_relative_to(checkout) or not path.is_file() for path in files):
            raise ValueError("Keep sandbox certificate, key and trust files outside the checkout.")
        if self.country != "fj" and any((parent / ".git").exists() for path in files for parent in path.parents):
            raise ValueError("Keep the shared sandbox credentials outside Git.")
        try:
            context = ssl.create_default_context()
            if ca_file:
                context.load_verify_locations(cafile=str(files[2]))
            context.load_cert_chain(files[0], files[1], password=lambda: password or "")
        except (OSError, ValueError):
            raise ValueError("Could not load the V-SDC sandbox certificate or trust files.") from None
        return context

    def status(self, reference):
        request, separator, invoice = reference.rpartition("|")
        if (not separator or not 1 <= len(request) <= 32 or not request.isprintable()
                or request in (".", "..") or any(char in request for char in "/\\?#")
                or not re.fullmatch(r"[A-Z0-9]{8}-[A-Z0-9]{8}-[0-9]+", invoice)):
            raise ValueError("Use the original request ID and the expected SDC invoice number.")
        if self.context is None:
            if not self.live_origin or not self.pac:
                raise SubmissionStatusError("Configure the sandbox origin, PAC and POS credentials for a live receipt.")
            try:
                self.context = self.load_context()
            except (ValueError, OSError):
                raise SubmissionStatusError("The sandbox POS credentials for a live read are unavailable.") from None
        path = "/api/v3/invoices/" + quote(request, safe="")
        try:
            with closing(HTTPSConnection(self.host, context=self.context, timeout=15)) as connection:
                connection.request("GET", path, headers={"Accept": "application/json", "PAC": self.pac,
                                                         "Accept-Language": "en-" + self.country.upper()})
                with connection.getresponse() as response:
                    if response.status != 200:
                        raise SubmissionStatusError("The V-SDC did not return a signed invoice.")
                    raw = response.read(LIMIT + 1)
            if len(raw) > LIMIT:
                raise SubmissionStatusError("The signed invoice response exceeded the read limit.")
            receipt = json.loads(raw, object_pairs_hook=single_fields)
            if not isinstance(receipt, dict) or receipt.get("invoiceNumber") != invoice:
                raise SubmissionStatusError("The V-SDC did not return the expected invoice.")
            requested_by, signed_by, counter = invoice.split("-")
            if (receipt.get("requestedBy") != requested_by or receipt.get("signedBy") != signed_by
                    or type(receipt.get("totalCounter")) is not int or receipt["totalCounter"] != int(counter)
                    or not isinstance(receipt.get("signature"), str)
                    or not base64.b64decode(receipt["signature"], validate=True)):
                raise SubmissionStatusError("The signed invoice fields did not match.")
            if self.country != "fj":
                stamp = receipt.get("sdcDateTime")
                if receipt.get("tin") != self.issuer:
                    raise SubmissionStatusError("The shared sandbox did not identify the selected issuer and receipt time.")
                return {"state": "Signed invoice returned", "source": SHARED_SOURCE, "environment": "test",
                        "sdc_time": receipt_time(stamp), "events": []}
        except (OSError, HTTPException, ValueError, RecursionError):
            raise SubmissionStatusError("Could not read the signed invoice from the sandbox.") from None
        return {"state": "Signed invoice returned", "events": []}

    def binding(self, reference):
        return sha256(json.dumps([self.country, self.host, self.issuer, reference],
                                 ensure_ascii=True, separators=(",", ":")).encode()).hexdigest()


FijiTaxCoreSandbox = TaxCoreSandbox
