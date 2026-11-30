"""Submit one prepared CIUS-PT invoice to FE-AP preproduction and follow its processing."""

from base64 import b64decode
from contextlib import closing
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3
from uuid import UUID

from adapters.filing_soap import exchange, parse_xml
from adapters.portugal_feap import CAC, CBC, STATES, FeapPreproduction, child, value, vat
from adapters.submission_status import SubmissionStatusError


ALIAS = "my-feap-test"
PILOT = "@feap-invoice-pilot"
KIND = "FE-AP preproduction invoice upload"
HOST = "ppr-svc.feap.gov.pt"
BASE = "/Doc.WebApi.Services/api/"
LIMIT = 2 * 1024 * 1024
INVOICE = "{urn:oasis:names:specification:ubl:schema:xsd:Invoice-2}Invoice"
EXT = "{urn:oasis:names:specification:ubl:schema:xsd:CommonExtensionComponents-2}"
DS = "{http://www.w3.org/2000/09/xmldsig#}"
XA = "{http://uri.etsi.org/01903/v1.3.2#}"
QUEUE_SOURCE = "Operator-saved FE-AP status message"
PROCESS = {"finished": "FE-AP processing finished", "error": "FE-AP processing error"}


def read_private(path):
    if path.resolve() != path or not path.is_file():
        raise ValueError("Use the original file in the private FE-AP directory.")
    with path.open("rb") as stream:
        data = stream.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("The FE-AP file exceeds the read limit.")
    return data


def prepare_invoice(raw, seller, buyer):
    root = parse_xml(raw)
    number, issued = value(root, "ID"), value(root, "IssueDate")
    line = child(root, CAC + "InvoiceLine")
    signature, = root.findall(f"{EXT}UBLExtensions/{EXT}UBLExtension/{EXT}ExtensionContent/{DS}Signature")
    signature_value = child(signature, DS + "SignatureValue")
    if (root.tag != INVOICE or not value(root, "CustomizationID").startswith("urn:cen.eu:en16931:2017#compliant#urn:feap.gov.pt:CIUS-PT:")
            or value(root, "InvoiceTypeCode") != "380" or value(root, "DocumentCurrencyCode") != "EUR"
            or not re.fullmatch(r"FT GOVAPI/[1-9][0-9]{0,8}", number) or date.fromisoformat(issued).isoformat() != issued
            or value(child(line, CAC + "Item"), "Name") != "GovAPI synthetic test service" or root.findall(".//" + CAC + "Attachment")
            or not signature_value.text or not signature.findall(f"{DS}Object/{XA}QualifyingProperties/{XA}SignedProperties")
            or not signature.findall(f"{DS}SignedInfo/{DS}Reference")):
        raise ValueError("Prepare one signed synthetic domestic CIUS-PT invoice for the controlled buyer.")
    for role, expected in (("AccountingSupplierParty", seller), ("AccountingCustomerParty", buyer)):
        if vat(child(root, CAC + role), "Party") != expected:
            raise ValueError("The invoice parties differ from the configured participants.")
    return number, issued


def unique_pairs(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Ambiguous FE-AP response.")
    return obj


def result_data(path):
    reply = json.loads(read_private(path), object_pairs_hook=unique_pairs)
    if (not isinstance(reply, dict) or reply.get("IsValid") is not True or reply.get("ResultCode") != 200
            or reply.get("Errors") != [] or not isinstance(reply.get("ResultData"), dict)):
        raise ValueError("Expected one successful FE-AP queue response.")
    return reply["ResultData"]


def read_guid(text):
    if not isinstance(text, str):
        raise ValueError("Expected an FE-AP request ID.")
    guid = UUID(text)
    if not guid.int or str(guid) != text.lower():
        raise ValueError("Invalid FE-AP request ID.")
    return str(guid)


class FeapPilot(FeapPreproduction):
    def __init__(self, token, directory, seller, buyer):
        super().__init__(token, seller)
        if seller == buyer or not re.fullmatch(r"PT[0-9]{9}", buyer):
            raise ValueError("Configure the separate Portuguese preproduction buyer.")
        self.buyer = buyer
        self.root = Path(directory).expanduser().resolve()
        self.db = self.root / "feap-test.sqlite3"
        if (not self.root.is_dir() or any((p / ".git").exists() for p in (self.root, *self.root.parents))
                or self.db.resolve() != self.db):
            raise ValueError("Keep the invoice and journal in a private directory outside Git.")
        self.raw = read_private(self.root / "invoice.xml")
        try:
            self.number, self.issued = prepare_invoice(self.raw, seller, buyer)
        except (SubmissionStatusError, ValueError):
            raise ValueError("Check the signed CIUS-PT fixture, configured parties and invoice line.") from None
        self.digest = sha256(self.raw).hexdigest()
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS attempt (slot INTEGER PRIMARY KEY CHECK(slot=1), digest TEXT NOT NULL, request_id TEXT)")
            self.row(db)

    def row(self, db):
        row = db.execute("SELECT digest, request_id FROM attempt WHERE slot=1").fetchone()
        if row and row[0] != self.digest:
            raise ValueError("The journal belongs to another invoice.")
        return row

    def request(self, method, path, body=None):
        headers = {"Authorization": "Bearer " + self.token}
        if body is not None:
            headers["Content-Type"] = "application/xml"
        return exchange(None, HOST, 443, method, BASE + path, headers, body)[0]

    def send_one(self):
        with closing(sqlite3.connect(self.db)) as db:
            with db:
                db.execute("BEGIN IMMEDIATE")
                if self.row(db):
                    return {"state": "An attempt is already recorded. Read its status."}
                db.execute("INSERT INTO attempt(slot,digest) VALUES(1,?)", (self.digest,))
            try:
                raw = self.request("POST", "async/plain/ProcessDocument/country/PT/INVOICE/false", self.raw)
                request_id = read_guid(raw.decode("ascii").strip())
            except (SubmissionStatusError, ValueError):
                return {"state": "Submission unconfirmed. Reconcile with the supplier's preproduction account."}
            with db:
                db.execute("UPDATE attempt SET request_id=? WHERE slot=1", (request_id,))
        return {"state": "FE-AP assigned a request ID."}

    def binding(self, reference):
        with closing(sqlite3.connect(self.db)) as db:
            row = self.row(db)
        if reference != PILOT or not row or not row[1]:
            raise ValueError("Select the confirmed FE-AP submission from its original journal.")
        return sha256(f"pt|preproduction|{self.digest}|{row[1]}".encode()).hexdigest()

    def queue_status(self):
        listed, message = self.root / "queued.json", self.root / "message.json"
        if not listed.exists() and not message.exists():
            return {}
        try:
            entries = result_data(listed)["MessageIds"]
            data = result_data(message)
            key = data["MessageId"]
            if (not isinstance(key, str) or not key.strip() or len(key) > 256 or data["Receiver"] != self.supplier
                    or data["Sender"].strip() != "FEAP_PT" or data["ContentType"] != "application/xml"
                    or not isinstance(entries, list) or data.get("Status") != "QUEUE"):
                raise ValueError
            matches = [x for x in entries if isinstance(x, dict) and x.get("MessageId") == key]
            if (len(matches) != 1 or matches[0].get("Receiver") != self.supplier or matches[0].get("Status") != "QUEUE"
                    or matches[0]["Sender"].strip() != data["Sender"].strip()):
                raise ValueError
            xml = b64decode(data["Base64Data"], validate=True)
            code = self.document_status(xml, self.buyer, self.issued, self.number)
            day = value(parse_xml(xml), "IssueDate")
            if date.fromisoformat(day).isoformat() != day:
                raise ValueError
            return {"message_status": STATES[code], "message_date": day, "message_source": QUEUE_SOURCE}
        except (AttributeError, KeyError, OSError, TypeError, ValueError, SubmissionStatusError):
            return {"message_status": "Queue message unconfirmed"}

    def status(self, reference):
        if reference != PILOT:
            return super().status(reference)
        result = {"kind": KIND, "environment": "test", "events": []}
        with closing(sqlite3.connect(self.db)) as db:
            row = self.row(db)
        if not row or not row[1]:
            return {**result, "state": "Submission unconfirmed" if row else "Not sent"}
        try:
            raw = self.request("GET", "AsyncProcessesMonitor/processDocument/result/" + row[1])
            obj = json.loads(raw, object_pairs_hook=unique_pairs)
            if not isinstance(obj, dict) or len(obj) != 1:
                raise ValueError
            key, state = next(iter(obj.items()))
            if read_guid(key) != row[1] or not isinstance(state, str) or state.lower() not in PROCESS:
                raise ValueError
        except (ValueError, SubmissionStatusError):
            return {**result, "state": "Processing result unconfirmed"}
        outcome = PROCESS[state.lower()]
        return {**result, "state": outcome, **(self.queue_status() if state.lower() == "finished" else {})}
