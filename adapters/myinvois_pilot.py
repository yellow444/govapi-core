"""Submit one operator-prepared synthetic invoice to the MyInvois sandbox."""

from base64 import b64encode
from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
from http.client import HTTPSConnection, HTTPException
import json
from pathlib import Path
import re
import sqlite3
from xml.etree import ElementTree

from adapters.submission_status import MyInvoisSandbox, SubmissionStatusError, get_json


HOST = "preprod-api.myinvois.hasil.gov.my"
ROUTE = "/api/v1.0/documentsubmissions/"
ALIAS = "my-pilot-invoice"
PILOT = "@myinvois-pilot"
KIND = "MyInvois sandbox pilot invoice"
VALIDATED = "Invoice validated"
UID = re.compile(r"[A-Za-z0-9]{1,64}")
LIMIT = 300 * 1024
CBC = "{urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2}"


def prepare_invoice(path):
    with path.open("rb") as document:
        raw = document.read(LIMIT + 1)
    if not 0 < len(raw) <= LIMIT:
        raise ValueError("Prepare one invoice under the sandbox size limit.")
    try:
        content = raw.decode("utf-8-sig")
        if path.suffix.lower() == ".xml":
            if "<!" in content or "\0" in content:
                raise ValueError
            root = ElementTree.fromstring(content)
            if root.tag != "{urn:oasis:names:specification:ubl:schema:xsd:Invoice-2}Invoice":
                raise ValueError
            number, = root.findall(CBC + "ID")
            kind, = root.findall(CBC + "InvoiceTypeCode")
            code, invoice_type = number.text, kind.text
        else:
            root = json.loads(content)
            if root["_D"] != "urn:oasis:names:specification:ubl:schema:xsd:Invoice-2":
                raise ValueError
            doc, = root["Invoice"]
            number, = doc["ID"]
            kind, = doc["InvoiceTypeCode"]
            code, invoice_type = number["_"], kind["_"]
        if invoice_type != "01" or not isinstance(code, str) or not 1 <= len(code) <= 50 or not code.isprintable():
            raise ValueError
    except (ValueError, TypeError, KeyError, RecursionError, ElementTree.ParseError):
        raise ValueError("Prepare one UTF-8 UBL standard invoice with its internal code.") from None
    digest = sha256(raw).hexdigest()
    return {"format": path.suffix[1:].upper(), "codeNumber": code, "documentHash": digest,
            "document": b64encode(raw).decode("ascii")}


def submit(token, document):
    with closing(HTTPSConnection(HOST, timeout=20)) as connection:
        connection.request("POST", ROUTE, json.dumps({"documents": [document]}).encode(),
                           {"Authorization": "Bearer " + token, "Content-Type": "application/json", "Accept": "application/json"})
        with connection.getresponse() as response:
            if response.status in (400, 401, 403, 413):
                return "Submission request declined", None, None
            if response.status != 202:
                raise SubmissionStatusError("Check the original submission in the sandbox before any further filing.")
            raw = response.read(65537)
    if len(raw) > 65536:
        raise SubmissionStatusError("Unrecognized submission response.")
    result = json.loads(raw)
    accepted = result["acceptedDocuments"]
    rejected = result["rejectedDocuments"]
    if not isinstance(accepted, list) or not isinstance(rejected, list):
        raise SubmissionStatusError("Unrecognized acceptance or rejection list.")
    if not accepted and len(rejected) == 1 and rejected[0]["invoiceCodeNumber"] == document["codeNumber"]:
        return "Rejected on submission", None, None
    item, = accepted
    batch = result.get("submissionUid", result.get("submissionUID"))
    if ("submissionUid" in result and "submissionUID" in result and batch != result["submissionUID"]
            or rejected != [] or item["invoiceCodeNumber"] != document["codeNumber"]
            or not isinstance(batch, str) or not UID.fullmatch(batch)
            or not isinstance(item["uuid"], str) or not UID.fullmatch(item["uuid"])):
        raise SubmissionStatusError("Unmatched initial acceptance.")
    return "Accepted for processing", batch, item["uuid"]


def invoice_binding(batch, uuid, digest):
    if (not isinstance(batch, str) or not UID.fullmatch(batch) or not isinstance(uuid, str) or not UID.fullmatch(uuid)
            or not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest)):
        raise ValueError("The local MyInvois journal has no accepted invoice to match.")
    return sha256(f"my|{batch}|{uuid}|{digest}".encode()).hexdigest()


class MyInvoisPilot(MyInvoisSandbox):
    def __init__(self, token, directory):
        super().__init__(token)
        self.directory = Path(directory).expanduser().resolve()
        if not self.directory.is_dir() or any((p / ".git").exists() for p in (self.directory, *self.directory.parents)):
            raise ValueError("Choose an existing operator directory outside Git for the MyInvois pilot.")
        self.db = self.directory / "myinvois-pilot.sqlite3"
        if self.db.resolve() != self.db:
            raise ValueError("The MyInvois journal must be in the local pilot directory.")
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS invoice (id INTEGER PRIMARY KEY CHECK(id=1), "
                       "code TEXT NOT NULL, digest TEXT NOT NULL, state TEXT NOT NULL, batch TEXT, uuid TEXT)")

    def send_one(self):
        with closing(sqlite3.connect(self.db)) as db:
            if db.execute("SELECT id FROM invoice").fetchone():
                return {"state": "A submission attempt is already recorded. Check its status."}
            files = [self.directory / name for name in ("invoice.xml", "invoice.json") if (self.directory / name).is_file()]
            if len(files) != 1 or files[0].resolve().parent != self.directory:
                raise ValueError("Place exactly one synthetic invoice.xml or invoice.json in the pilot directory.")
            doc = prepare_invoice(files[0])
            with db:
                inserted = db.execute("INSERT OR IGNORE INTO invoice (id,code,digest,state) VALUES (1,?,?,?)",
                                      (doc["codeNumber"], doc["documentHash"], "Outcome unknown")).rowcount
            if not inserted:
                return {"state": "A submission attempt is already recorded. Check its status."}
            try:
                state, batch, uuid = submit(self.token, doc)
            except (OSError, HTTPException, AttributeError, KeyError, TypeError, ValueError, SubmissionStatusError):
                return {"state": "Outcome unknown"}
            with db:
                db.execute("UPDATE invoice SET state=?, batch=?, uuid=? WHERE id=1", (state, batch, uuid))
            return {"state": state}

    def archive_binding(self):
        """Identify the accepted invoice from the local journal without contacting MyInvois."""
        try:
            with closing(sqlite3.connect(self.db.as_uri() + "?mode=ro", uri=True)) as db:
                row = db.execute("SELECT batch,uuid,digest FROM invoice WHERE id=1").fetchone()
        except sqlite3.Error:
            raise ValueError("The local MyInvois journal could not be read.") from None
        if not row:
            raise ValueError("The local MyInvois journal has no accepted invoice to match.")
        return invoice_binding(*row)

    def status(self, reference):
        if reference != PILOT:
            return super().status(reference)
        try:
            with closing(sqlite3.connect(self.db)) as db:
                row = db.execute("SELECT state,code,batch,uuid,digest FROM invoice WHERE id=1").fetchone()
        except sqlite3.Error:
            raise SubmissionStatusError("The local MyInvois journal could not be read.") from None
        result = {"state": row[0] if row else "Not sent", "events": [], "kind": KIND, "environment": "test"}
        if not row or not row[2]:
            return result
        _, code, batch, uuid, digest = row
        try:
            binding = invoice_binding(batch, uuid, digest)
        except ValueError:
            raise SubmissionStatusError("Invalid pilot journal.") from None
        reply = get_json(HOST, ROUTE + batch + "?pageNo=1&pageSize=1", self.token)
        try:
            item, = reply["documentSummary"]
            if (reply["submissionUid"] != batch or type(reply["documentCount"]) is not int or reply["documentCount"] != 1
                    or item["submissionUid"] != batch or item["uuid"] != uuid or item["internalId"] != code
                    or item["status"] not in ("Submitted", "Valid", "Invalid", "Cancelled")):
                raise ValueError
            result["state"] = item["status"]
            result["binding"] = binding
            if item["status"] == "Valid":
                when = datetime.fromisoformat(item["dateTimeValidated"])
                if when.utcoffset() is None:
                    raise ValueError
                result["events"] = [{"type": VALIDATED, "timestamp": when.astimezone(timezone.utc).isoformat()}]
        except (KeyError, TypeError, ValueError, OverflowError):
            raise SubmissionStatusError("The sandbox did not return the selected pilot invoice.") from None
        return result
