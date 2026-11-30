"""Submit one operator-prepared UBL invoice to the ministry's SEF DEMO host."""

from contextlib import closing
from datetime import date
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
import json
from pathlib import Path
import re
import sqlite3
from uuid import uuid4
from xml.etree import ElementTree as ET

from adapters.serbia_sef import HOST, SefStatus, invoice_binding
from adapters.submission_status import SubmissionStatusError


ALIAS = "sef-test-invoice"
PILOT = "@sef-invoice-pilot"
LIMIT = 512 * 1024
NS = {k: "urn:oasis:names:specification:ubl:schema:xsd:" + v + "-2"
      for k, v in (("i", "Invoice"), ("c", "CommonBasicComponents"), ("a", "CommonAggregateComponents"))}


def read_document(raw, supplier, customer):
    """Select the invoice, its endpoint parties, currency, totals and all line identities/amounts."""
    if len(raw) > LIMIT:
        raise ValueError("The SEF pilot accepts one invoice up to 512 KiB.")
    try:
        text = raw.decode("utf-8-sig")
        if "<!" in text or "\0" in text:
            raise ValueError
        root = ET.fromstring(text)
        if root.tag != "{" + NS["i"] + "}Invoice":
            raise ValueError

        def element(parent, path):
            node, = parent.findall(path, NS)
            if node.text is None or list(node) or not node.text.strip():
                raise ValueError
            return node

        def amount(parent, path):
            node = element(parent, path)
            value = Decimal(node.text)
            if node.get("currencyID") != currency or not value.is_finite():
                raise ValueError
            return value

        for role, expected in (("AccountingSupplierParty", supplier), ("AccountingCustomerParty", customer)):
            party_block, = root.findall(f"a:{role}", NS)
            party, = party_block.findall("a:Party", NS)
            endpoint = element(party, "c:EndpointID")
            if (endpoint.get("schemeID") != "9948" or endpoint.text != expected
                    or element(party, "a:PartyTaxScheme/c:CompanyID").text != "RS" + expected):
                raise ValueError
            for party_id in party.findall("a:PartyIdentification/c:ID", NS):
                if (party_id.text or "").strip().upper().startswith("JBKJS"):
                    raise ValueError
        if element(root, "c:InvoiceTypeCode").text != "380":
            raise ValueError
        number = element(root, "c:ID").text
        issued = date.fromisoformat(element(root, "c:IssueDate").text)
        currency = element(root, "c:DocumentCurrencyCode").text
        total = amount(root, "a:LegalMonetaryTotal/c:PayableAmount")
        lines = {}
        for line in root.findall("a:InvoiceLine", NS):
            key = element(line, "c:ID").text
            if key in lines:
                raise ValueError
            qty = element(line, "c:InvoicedQuantity")
            quantity = Decimal(qty.text)
            if not quantity.is_finite() or quantity <= 0:
                raise ValueError
            lines[key] = (quantity, qty.get("unitCode"), amount(line, "c:LineExtensionAmount"),
                          element(line, "a:Item/c:Name").text, amount(line, "a:Price/c:PriceAmount"))
        if not lines or not re.fullmatch(r"[A-Z]{3}", currency):
            raise ValueError
        return number, issued, currency, total, lines
    except (ValueError, TypeError, InvalidOperation, ET.ParseError):
        raise ValueError("Prepare a UTF-8 type 380 UBL invoice for the configured DEMO endpoints.") from None


def request(key, method, path, body=None):
    accept = "application/json" if method == "POST" else "application/xml"
    headers = {"ApiKey": key, "Accept": accept}
    if body is not None:
        headers["Content-Type"] = "application/xml"
    with closing(HTTPSConnection(HOST, timeout=15)) as connection:
        connection.request(method, "/api/publicApi/sales-invoice/" + path, body=body, headers=headers)
        with connection.getresponse() as reply:
            if reply.status != 200:
                raise SubmissionStatusError("SEF did not confirm the requested operation.")
            data = reply.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise SubmissionStatusError("The SEF reply exceeded the pilot size limit.")
    return data


class SefPilot(SefStatus):
    def __init__(self, key, directory, supplier, customer, change_day=None):
        super().__init__(key)
        if not all(re.fullmatch(r"[0-9]{9}", value) for value in (supplier, customer)):
            raise ValueError("Configure the DEMO issuer and recipient PIBs.")
        self.parties = (supplier, customer)
        self.day = date.fromisoformat(change_day).isoformat() if change_day else None
        root = Path(directory).expanduser().resolve()
        if not root.is_dir() or any((p / ".git").exists() for p in (root, *root.parents)):
            raise ValueError("Keep the SEF pilot directory outside Git.")
        self.db = root / "sef-demo.sqlite3"
        path = root / "invoice.xml"
        if path.resolve() != path or self.db.resolve() != self.db:
            raise ValueError("Keep the SEF input and journal in the pilot directory.")
        with path.open("rb") as file:
            self.raw = file.read(LIMIT + 1)
        self.invoice = read_document(self.raw, *self.parties)
        self.digest = sha256(self.raw).hexdigest()
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS attempt (slot INTEGER PRIMARY KEY CHECK(slot=1), digest TEXT NOT NULL, "
                       "request_id TEXT NOT NULL, number TEXT)")
            self.existing(db)

    def existing(self, db):
        row = db.execute("SELECT digest, number FROM attempt WHERE slot=1").fetchone()
        if row and row[0] != self.digest:
            raise ValueError("Keep the original invoice with its journal. This directory contains a different attempt.")
        return row

    def send_one(self):
        with closing(sqlite3.connect(self.db)) as db:
            with db:
                db.execute("BEGIN IMMEDIATE")
                if self.existing(db):
                    return {"state": "An attempt is recorded. Read its status."}
                request_id = str(uuid4())
                db.execute("INSERT INTO attempt VALUES (1, ?, ?, NULL)", (self.digest, request_id))
            try:
                data = request(self.api_key, "POST", "ubl?sendToCir=No&executeValidation=true&requestId=" + request_id, self.raw)
                response = json.loads(data)
                if not isinstance(response, dict):
                    raise ValueError
                number, = [response[key] for key in ("salesInvoiceId", "SalesInvoiceId") if key in response]
                if type(number) is not int or not 0 < number <= 2**63 - 1:
                    raise ValueError
            except (OSError, HTTPException, ValueError, RecursionError, SubmissionStatusError):
                return {"state": "Outcome unconfirmed. Reconcile with the DEMO issuer account."}
            with db:
                db.execute("UPDATE attempt SET number=? WHERE slot=1", (str(number),))
        return {"state": "SEF returned a sales invoice ID. Read the status to match its UBL."}

    def reference_binding(self, reference):
        if reference != PILOT:
            return invoice_binding(reference)
        with closing(sqlite3.connect(self.db)) as db:
            row = self.existing(db)
        if not row or row[1] is None:
            raise ValueError("The SEF pilot has no returned sales invoice number.")
        return invoice_binding(row[1])

    def status(self, reference):
        if reference != PILOT:
            return super().status(reference)
        with closing(sqlite3.connect(self.db)) as db:
            row = self.existing(db)
        if not row or row[1] is None:
            return {"state": "Outcome unconfirmed" if row else "Not submitted", "events": []}
        number = row[1]
        try:
            data = request(self.api_key, "GET", "xml?invoiceId=" + number)
            if read_document(data, *self.parties) != self.invoice:
                raise ValueError
        except (OSError, HTTPException, ValueError):
            raise SubmissionStatusError("The original UBL could not be matched to the prepared invoice.") from None
        return super().status(number + "|" + self.day if self.day else number)
