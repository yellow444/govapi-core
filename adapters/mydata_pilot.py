"""One small synthetic service invoice on AADE's ERP development channel."""

from contextlib import closing
from datetime import date
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import re
import sqlite3
from uuid import uuid4
from xml.etree import ElementTree as ET

from adapters.filing_soap import exchange, parse_xml
from adapters.greece_mydata import HOST, NS, MyDataReader
from adapters.submission_status import SubmissionStatusError


ALIAS = "my-mydata-test"
PILOT = "@mydata-erp-test"
KIND = "AADE development ERP invoice"
MATCHED = "Transmitted invoice matched in myDATA"
PENDING = "MARK assigned; invoice read-back pending"
CLASS = "{https://www.aade.gr/myDATA/incomeClassificaton/v1.0}"
UID = re.compile(r"[A-Fa-f0-9]{40}")
MARK = re.compile(r"[1-9][0-9]{0,18}")


def invoice_document(seller, buyer, issue_date, series):
    def node(parent, tag, value=None):
        child = ET.SubElement(parent, tag)
        child.text = value
        return child

    def fields(parent, **values):
        for tag, value in values.items():
            node(parent, NS + tag, value)

    def classification(parent):
        block = node(parent, NS + "incomeClassification")
        for tag, value in (("classificationType", "E3_561_001"), ("classificationCategory", "category1_3"), ("amount", "1.00")):
            node(block, CLASS + tag, value)

    root = ET.Element(NS + "InvoicesDoc")
    invoice = node(root, NS + "invoice")
    for tag, vat in (("issuer", seller), ("counterpart", buyer)):
        fields(node(invoice, NS + tag), vatNumber=vat, country="GR", branch="0")
    fields(node(invoice, NS + "invoiceHeader"), series=series, aa="1", issueDate=issue_date,
           invoiceType="2.1", currency="EUR")
    fields(node(node(invoice, NS + "paymentMethods"), NS + "paymentMethodDetails"), type="5", amount="1.24")
    line = node(invoice, NS + "invoiceDetails")
    fields(line, lineNumber="1", netValue="1.00", vatCategory="1", vatAmount="0.24")
    classification(line)
    summary = node(invoice, NS + "invoiceSummary")
    fields(summary, totalNetValue="1.00", totalVatAmount="0.24", totalWithheldAmount="0.00",
           totalFeesAmount="0.00", totalStampDutyAmount="0.00", totalOtherTaxesAmount="0.00",
           totalDeductionsAmount="0.00", totalGrossValue="1.24")
    classification(summary)
    return root


def scalar(parent, tag):
    (field,) = parent.findall(tag)
    if len(field) or field.attrib or field.text is None:
        raise ValueError
    return field.text


def assigned(raw):
    response = parse_xml(raw)
    if response.tag != "ResponseDoc" or len(response) != 1 or response[0].tag != "response":
        raise ValueError
    row = response[0]
    permitted = {"index", "invoiceUid", "invoiceMark", "qrUrl", "statusCode"}
    if (any(x.tag not in permitted for x in row) or len({x.tag for x in row}) != len(row)
            or scalar(row, "statusCode") != "Success" or row.find("index") is not None and scalar(row, "index") != "1"):
        raise ValueError
    uid, mark = scalar(row, "invoiceUid"), scalar(row, "invoiceMark")
    if not UID.fullmatch(uid) or not MARK.fullmatch(mark) or int(mark) > 2**63-1:
        raise ValueError
    return uid.upper(), mark


def same_content(expected, actual):
    if (expected.tag != actual.tag or actual.attrib or len(expected) != len(actual)
            or any(not same_content(a, b) for a, b in zip(expected, actual))):
        return False
    a, b = (expected.text or "").strip(), (actual.text or "").strip()
    if re.fullmatch(r"[0-9]+\.[0-9]{2}", a) and expected.tag != NS + "invoiceType":
        return bool(re.fullmatch(r"[0-9]{1,16}(?:\.[0-9]{1,6})?", b)) and Decimal(a) == Decimal(b)
    return a == b


class MyDataPilot(MyDataReader):
    def __init__(self, user_id, key, directory, seller, buyer, issue_date):
        super().__init__(user_id, key)
        if (seller == buyer or not all(re.fullmatch(r"[0-9]{9}", vat) for vat in (seller, buyer))
                or date.fromisoformat(issue_date).isoformat() != issue_date):
            raise ValueError("Configure two distinct controlled Greek development VAT numbers and an ISO issue date.")
        self.seller, self.buyer, self.issue_date = seller, buyer, issue_date
        root = Path(directory).expanduser().resolve()
        self.db = root / "mydata-dev.sqlite3"
        if not root.is_dir() or self.db.resolve() != self.db or any((p / ".git").exists() for p in (root, *root.parents)):
            raise ValueError("Keep the existing myDATA development journal directory outside Git.")
        self.context = sha256(f"gr|dev|2.0.2|{user_id}|{seller}|{buyer}|{issue_date}".encode()).hexdigest()
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS attempt (slot INTEGER PRIMARY KEY CHECK(slot=1), ctx TEXT NOT NULL,"
                       " series TEXT NOT NULL, uid TEXT, mark TEXT, matched INTEGER NOT NULL DEFAULT 0,"
                       " original BLOB NOT NULL)")
            self.current(db)

    def current(self, db):
        row = db.execute("SELECT ctx, series, uid, mark, matched, original FROM attempt WHERE slot=1").fetchone()
        if row and row[0] != self.context:
            raise ValueError("This development journal belongs to a different user, invoice date or party.")
        return row

    def original(self, series):
        return invoice_document(self.seller, self.buyer, self.issue_date, series)

    def send_one(self):
        with closing(sqlite3.connect(self.db)) as db:
            with db:
                db.execute("BEGIN IMMEDIATE")
                if self.current(db):
                    return {"state": "An attempt is already recorded. Check its status."}
                series = "GOVAPITEST" + uuid4().hex.upper()
                raw = ET.tostring(self.original(series), encoding="utf-8", xml_declaration=True)
                db.execute("INSERT INTO attempt(slot,ctx,series,original) VALUES(1,?,?,?)", (self.context, series, raw))
            try:
                data, _ = exchange(None, HOST, 443, "POST", "/SendInvoices",
                                   {**self.headers, "Content-Type": "application/xml"}, raw)
                uid, mark = assigned(data)
            except (SubmissionStatusError, ValueError):
                return {"state": "Submission unconfirmed. Reconcile the invoice in the ERP development account."}
            with db:
                db.execute("UPDATE attempt SET uid=?, mark=? WHERE ctx=? AND series=?", (uid, mark, self.context, series))
        return {"state": "AADE assigned an invoice MARK. Check the transmitted record."}

    def reference_binding(self, reference):
        with closing(sqlite3.connect(self.db)) as db:
            row = self.current(db)
        if reference != PILOT or not row or not row[3]:
            raise ValueError("The development invoice has no assigned MARK.")
        return sha256("|".join(row[:4]).encode() + b"|" + row[5]).hexdigest()

    def archived_match(self):
        with closing(sqlite3.connect(self.db)) as db:
            row = self.current(db)
            return bool(row and row[4])

    def status(self, reference):
        if reference != PILOT:
            return super().status(reference)
        result = {"kind": KIND, "environment": "test", "events": []}
        with closing(sqlite3.connect(self.db)) as db:
            row = self.current(db)
            if not row or not row[3]:
                return {**result, "state": "Submission unconfirmed" if row else "Not sent"}
            invoice = self.transmitted_invoice(row[3], allow_empty=True)
            if invoice is None:
                if self.current(db)[4]:
                    raise SubmissionStatusError("AADE no longer returns the previously matched invoice.")
                return {**result, "state": PENDING}
            try:
                if scalar(invoice, NS + "uid").upper() != row[2]:
                    raise ValueError
                for tag in ("uid", "mark", "qrCodeUrl", "downloadingInvoiceUrl"):
                    nodes = invoice.findall(NS + tag)
                    if nodes:
                        scalar(invoice, NS + tag)
                        invoice.remove(nodes[0])
                if not same_content(parse_xml(row[5])[0], invoice):
                    raise ValueError
            except ValueError:
                raise SubmissionStatusError("The transmitted record does not match the original development invoice.") from None
            with db:
                db.execute("UPDATE attempt SET matched=1 WHERE ctx=? AND mark=?", (self.context, row[3]))
        return {**result, "state": MATCHED}
