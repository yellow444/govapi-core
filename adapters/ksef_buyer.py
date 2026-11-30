"""Read one controlled FA(3) from the buyer's KSeF TEST context."""

import base64
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
import hashlib
import http.client
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from adapters.submission_status import SubmissionStatusError


KIND = "KSeF TEST buyer invoice"
STATE = "Invoice XML retrieved as buyer in KSeF TEST"
SOURCE = "Ministry of Finance · KSeF TEST buyer access"
HOST = "api-test.ksef.mf.gov.pl"
NUMBER = re.compile(r"buyer:([0-9]{10})-([0-9]{8})-[0-9A-F]{12}-[0-9A-F]{2}")
JWS = re.compile(r"[A-Za-z0-9_-]+\.([A-Za-z0-9_-]+)\.[A-Za-z0-9_-]+")
NS = {"f": "http://crd.gov.pl/wzor/2025/06/25/13775/"}
LIMIT = 2 * 1024 * 1024


def request(token, path, accept, criteria=None):
    conn = http.client.HTTPSConnection(HOST, timeout=7)
    headers = {"Authorization": "Bearer " + token, "Accept": accept}
    body = None
    if criteria is not None:
        body = json.dumps(criteria).encode()
        headers["Content-Type"] = "application/json"
    try:
        conn.request("GET" if body is None else "POST", path, body, headers)
        response = conn.getresponse()
        media_type = response.getheader("Content-Type", "").partition(";")[0].lower()
        if response.status != 200 or media_type != accept:
            raise SubmissionStatusError("The KSeF TEST buyer read was unsuccessful.")
        data = response.read(LIMIT + 1)
        if len(data) > LIMIT:
            raise SubmissionStatusError("The KSeF TEST response exceeds the supported size.")
        return data
    except (OSError, http.client.HTTPException):
        raise SubmissionStatusError("Could not reach KSeF TEST.") from None
    finally:
        conn.close()


def single_text(root, path):
    matches = root.findall(path, NS)
    if len(matches) != 1 or not matches[0].text or list(matches[0]):
        raise ValueError("Invalid original FA(3).")
    return matches[0].text


@dataclass(frozen=True)
class Original:
    raw: bytes
    digest: str
    submission_day: datetime
    seller: str
    buyer: str
    number: str
    issued: str


class KsefBuyer:
    def __init__(self, directory):
        self.directory = Path(directory).resolve()
        if self.directory.is_relative_to(Path(__file__).resolve().parents[1]) or not self.directory.is_dir():
            raise ValueError("Use a private buyer operation directory outside Core.")

    def read_file(self, name, limit):
        path = (self.directory / name).resolve()
        if path.parent != self.directory:
            raise ValueError("Use a file in the buyer operation directory.")
        try:
            with path.open("rb") as source:
                data = source.read(limit + 1)
        except OSError:
            raise ValueError("A required buyer operation file is unavailable.") from None
        if not data or len(data) > limit:
            raise ValueError("Invalid buyer operation file size.")
        return data

    def original(self, reference):
        match = NUMBER.fullmatch(reference)
        if not match:
            raise ValueError("Select an individual KSeF TEST number.")
        day = datetime.strptime(match[2], "%Y%m%d").replace(tzinfo=timezone.utc)
        raw = self.read_file("original.xml", LIMIT)
        digest = base64.b64encode(hashlib.sha256(raw).digest()).decode("ascii")
        if self.read_file("original.sha256", 128).decode("ascii").strip() != digest:
            raise ValueError("The local FA(3) differs from the recorded original.")
        # This single synthetic workflow uses the original UTF-8 FA(3) bytes.
        xml = raw.decode("utf-8-sig")
        if "<!DOCTYPE" in xml.upper() or "\x00" in xml:
            raise ValueError("Unsupported FA(3) encoding or document type.")
        try:
            root = ET.fromstring(xml)
        except ET.ParseError:
            raise ValueError("Invalid original FA(3).") from None
        forms = root.findall("f:Naglowek/f:KodFormularza", NS)
        if (root.tag != "{" + NS["f"] + "}Faktura" or len(forms) != 1
                or forms[0].get("kodSystemowy") != "FA (3)" or forms[0].get("wersjaSchemy") != "1-0E"
                or forms[0].text != "FA"):
            raise ValueError("The original must be an FA(3) invoice.")
        seller = single_text(root, "f:Podmiot1/f:DaneIdentyfikacyjne/f:NIP")
        buyer = single_text(root, "f:Podmiot2/f:DaneIdentyfikacyjne/f:NIP")
        number = single_text(root, "f:Fa/f:P_2")
        if (seller != match[1] or not re.fullmatch(r"[0-9]{10}", buyer) or seller == buyer
                or self.read_file("seller-nip.txt", 32).decode("ascii").strip() != seller
                or self.read_file("buyer-nip.txt", 32).decode("ascii").strip() != buyer):
            raise ValueError("The original does not match the two configured TEST parties.")
        issued = single_text(root, "f:Fa/f:P_1")
        if date.fromisoformat(issued).isoformat() != issued:
            raise ValueError("Invalid FA(3) issue date.")
        return Original(raw, digest, day, seller, buyer, number, issued)

    @staticmethod
    def case_digest(reference, digest):
        return hashlib.sha256(f"pl|ksef-test|{reference}|{digest}".encode()).hexdigest()

    def binding(self, reference):
        return self.case_digest(reference, self.original(reference).digest)

    def status(self, reference):
        original = self.original(reference)
        token = self.read_file("buyer.token", 64 * 1024).decode("ascii").strip()
        encoded = JWS.fullmatch(token)
        if not encoded:
            raise ValueError("A buyer-context KSeF TEST access token is required.")
        claims = json.loads(base64.urlsafe_b64decode(encoded[1] + "==="))
        if not isinstance(claims, dict) or claims.get("cit") != "Nip" or claims.get("civ") != original.buyer:
            raise ValueError("Authenticate in the configured buyer's NIP context.")
        # Only the fixed TEST API validates this token and its right to read the document.
        number = reference.removeprefix("buyer:")
        day = original.submission_day
        try:
            start = day - timedelta(days=1)
            end = min(datetime.now(timezone.utc), day + timedelta(days=2))
        except OverflowError:
            raise ValueError("Invalid KSeF invoicing date window.") from None
        if start >= end:
            raise ValueError("Invalid KSeF invoicing date window.")
        criteria = {"subjectType": "Subject2", "ksefNumber": number, "dateRange": {
            "dateType": "Invoicing", "from": start.isoformat(), "to": end.isoformat()}}
        result = json.loads(request(token, "/v2/invoices/query/metadata?pageOffset=0&pageSize=10",
                                    "application/json", criteria))
        try:
            rows = result["invoices"]
            if (result["hasMore"] is not False or result["isTruncated"] is not False
                    or not isinstance(rows, list) or len(rows) != 1):
                raise ValueError("Expected one complete buyer metadata result.")
            row = rows[0]
            buyer_id = row["buyer"]["identifier"]
            if (row["ksefNumber"] != number or row["invoiceNumber"] != original.number
                    or row["seller"]["nip"] != original.seller or buyer_id["type"] != "Nip"
                    or buyer_id["value"] != original.buyer or row["invoiceHash"] != original.digest
                    or row["issueDate"] != original.issued or row["formCode"] != {
                        "systemCode": "FA (3)", "schemaVersion": "1-0E", "value": "FA"}):
                raise ValueError("The buyer metadata does not match the original invoice.")
        except (KeyError, TypeError):
            raise ValueError("Invalid KSeF buyer metadata.") from None
        if request(token, "/v2/invoices/ksef/" + number, "application/xml") != original.raw:
            raise ValueError("The buyer download differs from the original invoice bytes.")
        return {"kind": KIND, "state": STATE, "source": SOURCE, "environment": "test", "events": [],
                "binding": self.case_digest(reference, original.digest)}


class PolishRecords:
    def __init__(self, buyer, dispatch):
        self.buyer = buyer
        self.dispatch = dispatch

    def status(self, reference):
        if reference.startswith("buyer:"):
            return self.buyer.status(reference)
        return {"kind": "dispatch task", **self.dispatch.status(reference)}
