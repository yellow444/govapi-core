"""Certify one synthetic SFEC ERP sales invoice in the Republic of the Congo sandbox."""

from contextlib import closing
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
import json
from pathlib import Path
import re
import sqlite3
from uuid import UUID

from adapters.submission_status import SubmissionStatusError, bearer_token, get_json


HOST = "sandbox.api.sfec.gouv.cg"
PATH = "/api/v1/invoices"
ALIAS = "my-sfec-test"
PILOT = "@sfec-sandbox-pilot"
KIND = "SFEC sandbox sales invoice"
CERTIFIED = "Invoice fiscally certified"
AMOUNT = 1000


class RefusedInvoice(Exception):
    """A documented client-error response left certification unconfirmed."""


def prepared_invoice(number, niu):
    item = {"designation": "GovAPI synthetic test service", "type": "service", "quantity": 1,
            "unit_price": AMOUNT, "subtotal": AMOUNT, "discount_amount": 0, "amount_after_discount": AMOUNT,
            "net_amount": AMOUNT, "tax_rate": "0", "tax_amount": 0, "total_amount": AMOUNT}
    return {"invoice_id": number, "taxpayer_niu": niu, "invoice_type": "salesInvoice", "currency": "XAF",
            "recipient_type": "individual", "is_recipient_taxable": False, "items": [item], "subtotal": AMOUNT,
            "total_tax_t_amount": 0, "total_tax_r_amount": 0, "total_exempt_amount": AMOUNT, "total_tax_amount": 0,
            "discount_amount": 0, "total_line_discount_amount": 0, "additional_cent_tax": 0, "electronic_stamp_duty": 0,
            "total_amount": AMOUNT, "amount_due": AMOUNT}


def certified_time(value):
    if not isinstance(value, str) or not re.fullmatch(
            r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:\d{2})", value):
        raise ValueError
    return datetime.fromisoformat(value).astimezone(timezone.utc).isoformat()


def submit(key, invoice):
    with closing(HTTPSConnection(HOST, timeout=12)) as connection:
        connection.request("POST", PATH, json.dumps(invoice).encode(),
                           {"X-API-Key": key, "Accept": "application/json", "Content-Type": "application/json"})
        with connection.getresponse() as reply:
            if reply.status in (400, 401, 403, 404, 409, 422, 429):
                raise RefusedInvoice(reply.status)
            if reply.status != 201:
                raise SubmissionStatusError("SFEC did not confirm a new certification.")
            raw = reply.read(262145)
    if len(raw) > 262144:
        raise ValueError
    receipt = json.loads(raw)
    signature = receipt["signature"]
    if (not isinstance(signature, str) or not re.fullmatch("[a-f0-9]{64}", signature)
            or receipt["certification_number"] != signature or receipt["short_signature"] != signature[:20].upper()
            or receipt["identifier"] != receipt["short_signature"] or receipt["invoice_number"] != invoice["invoice_id"]
            or not isinstance(receipt["qr_code"], str) or not receipt["qr_code"].startswith("data:image/png;base64,")):
        raise ValueError
    return signature, certified_time(receipt["certification_date"])


class SfecPilot:
    def __init__(self, directory, key, niu, number, existing_reader=None):
        self.key = bearer_token(key)
        if not re.fullmatch("[a-zA-Z0-9]{1,20}", niu) or not re.fullmatch("GOVAPI-TEST-[0-9a-f]{32}", number):
            raise ValueError("Set the sandbox seller NIU and a fresh synthetic SFEC invoice number.")
        self.niu, self.number, self.existing_reader = niu, number, existing_reader
        root = Path(directory).expanduser().resolve()
        self.db = root / "sfec-test.sqlite3"
        if (not root.is_dir() or any((p / ".git").exists() for p in (root, *root.parents))
                or self.db.resolve() != self.db):
            raise ValueError("Use an existing directory outside Git for this SFEC sandbox journal.")
        self.scope = sha256(f"cg|{niu}|{number}".encode()).hexdigest()
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS invoice (slot INTEGER PRIMARY KEY CHECK(slot=1), "
                       "scope TEXT NOT NULL, attempted INTEGER NOT NULL, refusal INTEGER, signature TEXT, certified TEXT, uuid TEXT)")
            db.execute("INSERT OR IGNORE INTO invoice (slot,scope,attempted) VALUES (1,?,0)", (self.scope,))
            if db.execute("SELECT scope FROM invoice WHERE slot=1").fetchone() != (self.scope,):
                raise ValueError("This SFEC journal belongs to a different seller or ERP invoice.")

    def send_one(self):
        with closing(sqlite3.connect(self.db)) as db:
            with db:
                sent = db.execute("UPDATE invoice SET attempted=1 WHERE slot=1 AND scope=? AND attempted=0",
                                  (self.scope,)).rowcount
            if not sent:
                return {"state": "An attempt is recorded. Check the original invoice status."}
            try:
                signature, stamp = submit(self.key, prepared_invoice(self.number, self.niu))
            except RefusedInvoice as error:
                with db:
                    db.execute("UPDATE invoice SET refusal=? WHERE slot=1 AND scope=?", (error.args[0], self.scope))
                return {"state": f"Certification request refused (HTTP {error.args[0]})"}
            except (ValueError, TypeError, KeyError, RecursionError, OverflowError, OSError, HTTPException, SubmissionStatusError):
                return {"state": "Outcome unknown"}
            with db:
                db.execute("UPDATE invoice SET signature=?,certified=? WHERE slot=1 AND scope=?",
                           (signature, stamp, self.scope))
        return {"state": "Certification receipt recorded. Check status to match the invoice."}

    def archive_binding(self, timestamp=None):
        try:
            with closing(sqlite3.connect(self.db.as_uri() + "?mode=ro", uri=True)) as db:
                row = db.execute("SELECT uuid,signature,certified FROM invoice WHERE slot=1 AND scope=?",
                                 (self.scope,)).fetchone()
        except sqlite3.Error:
            raise ValueError("The private SFEC journal could not be read.") from None
        if not row or not all(row) or timestamp is not None and row[2] != timestamp:
            raise ValueError("This SFEC journal has no matched certification.")
        return sha256("|".join((self.scope, *row)).encode()).hexdigest()

    def status(self, reference):
        if reference != PILOT:
            if self.existing_reader is None:
                raise ValueError("Unknown SFEC invoice reference.")
            return self.existing_reader.status(reference)
        result = {"kind": KIND, "environment": "test", "state": "Not sent", "events": []}
        with closing(sqlite3.connect(self.db)) as db:
            attempted, refusal, signature, stamp, identifier = db.execute(
                "SELECT attempted,refusal,signature,certified,uuid FROM invoice WHERE slot=1 AND scope=?", (self.scope,)
            ).fetchone()
            if not attempted:
                return result
            if refusal:
                return {**result, "state": f"Certification request refused (HTTP {refusal})"}
            if signature is None:
                return {**result, "state": "Outcome unknown"}
            # The synchronous receipt gives the ERP number. The first matching
            # detail supplies the UUID used for subsequent reads.
            detail = get_json(HOST, PATH + "/" + (identifier or self.number), api_key=self.key,
                              api_key_header="X-API-Key", body_limit=2 * 1024 * 1024)
            try:
                actual = detail["id"]
                if (not isinstance(actual, str) or str(UUID(actual)) != actual or identifier and identifier != actual
                        or detail["invoice_number"] != self.number or detail["invoice_type"] != "salesInvoice"
                        or detail["seller_niu"] != self.niu or detail["certification_status"] != "certified"
                        or detail["certification_signature"] != signature or detail["certification_short_signature"] != signature[:20].upper()
                        or certified_time(detail["certification_date"]) != stamp or detail["buyer_type"] != "individual"
                        or detail["is_buyer_taxable"] is not False or detail["currency"] != "XAF"
                        or detail["items_json"] != prepared_invoice(self.number, self.niu)["items"]
                        or any(Decimal(detail[k]) != AMOUNT for k in ("total_ht", "total_ttc", "amount_due"))
                        or Decimal(detail["tva"]) != 0):
                    raise ValueError
                with db:
                    db.execute("UPDATE invoice SET uuid=COALESCE(uuid,?) WHERE slot=1 AND scope=?", (actual, self.scope))
                    if db.execute("SELECT uuid FROM invoice WHERE slot=1 AND scope=?", (self.scope,)).fetchone() != (actual,):
                        raise ValueError
            except (TypeError, KeyError, ValueError, InvalidOperation, OverflowError):
                raise SubmissionStatusError("SFEC did not return the matching invoice, seller and certification receipt.") from None
        return {**result, "state": "certified", "binding": self.archive_binding(),
                "events": [{"type": CERTIFIED, "timestamp": stamp}]}
