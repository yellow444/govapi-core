"""Recover the signed invoice returned for a known request at Fiji's sandbox V-SDC."""

import base64
from contextlib import closing
from http.client import HTTPException, HTTPSConnection
import json
from pathlib import Path
import re
import ssl
from urllib.parse import quote

from adapters.submission_status import SubmissionStatusError


HOST = "vsdc.sandbox.vms.frcs.org.fj"
LIMIT = 2 * 1024 * 1024


class FijiTaxCoreSandbox:
    def __init__(self, origin, pac, certificate, key, password=None, ca_file=None):
        if origin.lower().rstrip("/") != f"https://{HOST}" or not re.fullmatch(r"[!-~]+", pac):
            raise ValueError("Use the Fiji V-SDC sandbox origin from the certificate and its PAC.")
        checkout = Path(__file__).resolve().parents[1]
        files = [Path(path).resolve() for path in (certificate, key, *([ca_file] if ca_file else []))]
        if any(path.is_relative_to(checkout) or not path.is_file() for path in files):
            raise ValueError("Keep sandbox certificate, key and trust files outside the checkout.")
        try:
            self.context = ssl.create_default_context()
            if ca_file:
                self.context.load_verify_locations(cafile=str(files[2]))
            self.context.load_cert_chain(files[0], files[1], password=lambda: password or "")
        except (OSError, ValueError):
            raise ValueError("Could not load the Fiji sandbox certificate or trust files.") from None
        self.pac = pac

    def status(self, reference):
        request, separator, invoice = reference.rpartition("|")
        if (not separator or not 1 <= len(request) <= 32 or not request.isprintable()
                or request in (".", "..") or any(char in request for char in "/\\?#")
                or not re.fullmatch(r"[A-Z0-9]{8}-[A-Z0-9]{8}-[0-9]+", invoice)):
            raise ValueError("Use the original request ID and the expected SDC invoice number.")
        path = "/api/v3/invoices/" + quote(request, safe="")
        try:
            with closing(HTTPSConnection(HOST, context=self.context, timeout=15)) as connection:
                connection.request("GET", path, headers={"Accept": "application/json", "PAC": self.pac})
                with connection.getresponse() as response:
                    if response.status != 200:
                        raise SubmissionStatusError("The V-SDC did not return a signed invoice.")
                    raw = response.read(LIMIT + 1)
            if len(raw) > LIMIT:
                raise SubmissionStatusError("The signed invoice response exceeded the read limit.")
            receipt = json.loads(raw)
            if not isinstance(receipt, dict) or receipt.get("invoiceNumber") != invoice:
                raise SubmissionStatusError("The V-SDC did not return the expected invoice.")
            requested_by, signed_by, counter = invoice.split("-")
            if (receipt.get("requestedBy") != requested_by or receipt.get("signedBy") != signed_by
                    or type(receipt.get("totalCounter")) is not int or receipt["totalCounter"] != int(counter)
                    or not isinstance(receipt.get("signature"), str)
                    or not base64.b64decode(receipt["signature"], validate=True)):
                raise SubmissionStatusError("The signed invoice fields did not match.")
        except (OSError, HTTPException, ValueError, RecursionError):
            raise SubmissionStatusError("Could not read the signed invoice from the sandbox.") from None
        return {"state": "Signed invoice returned", "events": []}
