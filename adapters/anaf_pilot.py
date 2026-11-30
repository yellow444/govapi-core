"""Upload one prepared domestic invoice to ANAF TEST and match the returned original."""

from contextlib import closing
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
from io import BytesIO
from pathlib import Path
import re
import sqlite3
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile, ZIP_DEFLATED, ZIP_STORED
from zlib import error as CompressionError

from adapters.anaf_status import AnafInvoiceTest, STATUS_HEADER, STATES
from adapters.submission_status import SubmissionStatusError


ALIAS = "my-anaf-test"
PILOT = "@anaf-invoice-pilot"
KIND = "ANAF TEST sales invoice"
MATCHED = "ANAF returned the original uploaded invoice"
BASE = "/test/FCTEL/rest/"
UPLOAD_HEADER = "{mfp:anaf:dgti:spv:respUploadFisier:v1}header"
LIMIT = 512 * 1024
INDEX = re.compile(r"[1-9][0-9]{0,19}")
NS = {k: "urn:oasis:names:specification:ubl:schema:xsd:" + v + "-2" for k, v in
      (("c", "CommonBasicComponents"), ("a", "CommonAggregateComponents"), ("i", "Invoice"))}


def xml_document(raw):
    text = raw.decode("utf-8-sig")
    if "<!" in text or "\0" in text:
        raise ValueError("Choose UTF-8 XML without declarations for entities or embedded content.")
    return ET.fromstring(text)


def check_invoice(raw, seller, buyer):
    try:
        root = xml_document(raw)
        def value(path):
            node, = root.findall(path, NS)
            if len(node) or not node.text:
                raise ValueError
            return node.text
        if (root.tag != "{"+NS["i"]+"}Invoice" or len(raw) > LIMIT
                or not re.fullmatch(r"GOVAPI-TEST-[A-Za-z0-9-]{1,40}", value("c:ID"))
                or value("c:InvoiceTypeCode") != "380" or value("c:DocumentCurrencyCode") != "RON"
                or len(root.findall("a:InvoiceLine", NS)) != 1
                or value("a:InvoiceLine/a:Item/c:Name") != "GovAPI synthetic test service"
                or root.findall(".//a:Attachment", NS)):
            raise ValueError
        for tag, cif in (("AccountingSupplierParty", seller), ("AccountingCustomerParty", buyer)):
            block, = root.findall("a:"+tag+"/a:Party", NS)
            legal_id, = block.findall("a:PartyLegalEntity/c:CompanyID", NS)
            if legal_id.text not in (cif, "RO"+cif):
                raise ValueError
            for vat in block.findall("a:PartyTaxScheme/c:CompanyID", NS):
                if vat.text not in (cif, "RO"+cif):
                    raise ValueError
    except (ET.ParseError, UnicodeError, ValueError):
        raise ValueError("Prepare one ordinary synthetic RON UBL invoice for the configured TEST seller and buyer.") from None


def exchange(token, method, path, limit, body=None):
    headers = {"Authorization": "Bearer " + token, "Accept": "application/zip" if path.startswith("descarcare?") else "application/xml"}
    if body is not None:
        headers["Content-Type"] = "application/xml"
    with closing(HTTPSConnection("api.anaf.ro", timeout=12)) as conn:
        conn.request(method, BASE + path, body=body, headers=headers)
        with conn.getresponse() as response:
            if response.status != 200:
                raise SubmissionStatusError("ANAF did not confirm the requested TEST operation.")
            raw = response.read(limit + 1)
    if len(raw) > limit:
        raise SubmissionStatusError("ANAF returned an oversized reply.")
    return raw


def matches_original(data, original):
    try:
        with ZipFile(BytesIO(data)) as archive:
            entries = archive.infolist()
            if (len(entries) != 2 or len({x.filename for x in entries}) != 2 or any(
                    x.is_dir() or x.flag_bits & 1 or x.file_size > LIMIT
                    or x.compress_type not in (ZIP_STORED, ZIP_DEFLATED) for x in entries)):
                return False
            contents = []
            for item in entries:
                with archive.open(item) as handle:
                    contents.append(handle.read(LIMIT + 1))
            if contents.count(original) != 1:
                return False
            signature, = [doc for doc in contents if doc != original]
            return xml_document(signature).tag == "{http://www.w3.org/2000/09/xmldsig#}Signature"
    except (BadZipFile, CompressionError, OSError, UnicodeError, ET.ParseError, ValueError, RuntimeError):
        return False


class AnafPilot(AnafInvoiceTest):
    def __init__(self, token, directory, seller, buyer):
        super().__init__(token)
        if seller == buyer or not all(re.fullmatch(r"[1-9][0-9]{1,9}", v) for v in (seller, buyer)):
            raise ValueError("Set two distinct domestic TEST seller and buyer CIFs.")
        self.seller = seller
        root = Path(directory).expanduser().resolve()
        file, self.db = root / "invoice.xml", root / "anaf-test.sqlite3"
        if (not root.is_dir() or any((p / ".git").exists() for p in (root, *root.parents))
                or file.resolve() != file or self.db.resolve() != self.db or not file.is_file()):
            raise ValueError("Keep the ANAF pilot directory, original invoice and journal outside Git.")
        with file.open("rb") as stream:
            self.raw = stream.read(LIMIT + 1)
        check_invoice(self.raw, seller, buyer)
        self.digest = sha256(self.raw).hexdigest()
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS attempt (slot INTEGER PRIMARY KEY CHECK(slot=1), digest TEXT NOT NULL, upload_id TEXT)")
            self.existing(db)

    def existing(self, db):
        row = db.execute("SELECT digest, upload_id FROM attempt WHERE slot = 1").fetchone()
        if row and row[0] != self.digest:
            raise ValueError("The ANAF journal is pinned to a different invoice.")
        return row

    def send_one(self):
        with closing(sqlite3.connect(self.db)) as db:
            with db:
                db.execute("BEGIN IMMEDIATE")
                if self.existing(db):
                    return {"state": "An attempt is already recorded. Check its status."}
                db.execute("INSERT INTO attempt(slot, digest) VALUES(1, ?)", (self.digest,))
            try:
                response = exchange(self.token, "POST", "upload?standard=UBL&cif="+self.seller, 64*1024, self.raw)
                header = xml_document(response)
                index = header.get("index_incarcare", "")
                if header.tag != UPLOAD_HEADER or len(header) or header.get("ExecutionStatus") != "0" or not INDEX.fullmatch(index):
                    raise ValueError
            except (SubmissionStatusError, HTTPException, OSError, ET.ParseError, UnicodeError, ValueError):
                return {"state": "Upload unconfirmed. Check the taxpayer's TEST account before any further attempt."}
            with db:
                db.execute("UPDATE attempt SET upload_id=? WHERE slot=1 AND digest=?", (index, self.digest))
        return {"state": "ANAF assigned an upload index. Read the processing status."}

    def reference_binding(self, reference):
        if reference != PILOT:
            raise ValueError("Select the original ANAF pilot invoice.")
        with closing(sqlite3.connect(self.db)) as db:
            row = self.existing(db)
        if not row or not row[1]:
            raise ValueError("ANAF has not confirmed an upload index.")
        return sha256(f"ro|test|{self.digest}|{row[1]}".encode()).hexdigest()

    def status(self, reference):
        if reference != PILOT:
            return super().status(reference)
        with closing(sqlite3.connect(self.db)) as db:
            row = self.existing(db)
        result = {"kind": KIND, "environment": "test", "events": [], "receipt_matched": False}
        if not row or not row[1]:
            return {**result, "state": "Upload unconfirmed" if row else "Not sent"}
        try:
            header = xml_document(exchange(self.token, "GET", "stareMesaj?id_incarcare="+row[1], 64*1024))
            code = header.get("stare")
            if header.tag != STATUS_HEADER or len(header) or code not in STATES:
                raise ValueError
            if code == "ok":
                download = header.get("id_descarcare", "")
                if INDEX.fullmatch(download):
                    try:
                        data = exchange(self.token, "GET", "descarcare?id="+download, 2*LIMIT)
                        result["receipt_matched"] = matches_original(data, self.raw)
                    except (SubmissionStatusError, HTTPException, OSError):
                        pass  # The authenticated processing status was already read.
        except (ValueError, UnicodeError, ET.ParseError, HTTPException, OSError):
            raise SubmissionStatusError("ANAF did not return a usable status or matching original.") from None
        return {**result, "state": STATES[code]}
