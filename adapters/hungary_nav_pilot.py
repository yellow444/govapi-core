"""Send a single CREATE report to NAV TEST after explicit local confirmation."""

import base64
from contextlib import closing
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import re
import secrets
import sqlite3
from xml.etree import ElementTree as ET

from adapters.hungary_nav import INVOICE_LIMIT, NavStatusError, TX, binary_value, invoice_identity, scalar


ALIAS = "my-nav-test-report"
PILOT = "@nav-test-report"


def timestamp(value):
    if not value.endswith("Z"):
        raise ValueError
    return datetime.fromisoformat(value[:-1] + "+00:00")


class NavPilot:
    def __init__(self, client, directory, recipient, exchange_key):
        if not re.fullmatch(r"[0-9]{8}", recipient) or client.taxpayer == recipient:
            raise ValueError("Configure a separate controlled domestic TEST buyer.")
        if not exchange_key.isascii() or len(exchange_key) != 16:
            raise ValueError("Configure the TEST technical user's 16-character exchange key.")
        self.client = client
        self.key = exchange_key.encode("ascii")
        root = Path(directory).expanduser().resolve()
        path = root / "invoice.xml"
        self.db = root / "nav-test.sqlite3"
        if (not root.is_dir() or any((p / ".git").exists() for p in (root, *root.parents))
                or not path.is_file() or path.resolve() != path or self.db.resolve() != self.db
                or self.db.exists() and not self.db.is_file()):
            raise ValueError("Use a private external NAV pilot directory for the original invoice and journal.")
        with path.open("rb") as file:
            self.raw = file.read(INVOICE_LIMIT + 1)
        invoice_identity(self.raw, client.taxpayer, recipient)
        self.digest = hashlib.sha256(self.raw).hexdigest()
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS attempt (slot INTEGER PRIMARY KEY CHECK(slot=1), "
                       "digest TEXT NOT NULL, request_id TEXT NOT NULL, transaction_id TEXT)")
            self.existing(db)

    def existing(self, db):
        row = db.execute("SELECT digest, transaction_id FROM attempt WHERE slot=1").fetchone()
        if row and row[0] != self.digest:
            raise ValueError("The journal is pinned to a different original invoice.")
        return row

    def token(self):
        try:
            from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
            from cryptography.hazmat.primitives.padding import PKCS7
        except ImportError:
            raise NavStatusError("Install cryptography in the Core environment.") from None
        request_id = secrets.token_hex(15)
        root = self.client.envelope("tokenExchange", request_id, datetime.now(timezone.utc))
        result = self.client.exchange("tokenExchange", ET.tostring(root, encoding="utf-8"), request_id)
        try:
            start = timestamp(scalar(result, "a:tokenValidityFrom"))
            end = timestamp(scalar(result, "a:tokenValidityTo"))
            if not start <= datetime.now(timezone.utc) < end:
                raise ValueError
            encrypted = binary_value(result, "a:encodedExchangeToken")
            decryptor = Cipher(algorithms.AES(self.key), modes.ECB()).decryptor()
            unpad = PKCS7(128).unpadder()
            value = unpad.update(decryptor.update(encrypted) + decryptor.finalize()) + unpad.finalize()
            if not re.fullmatch(rb"[!-~]{1,50}", value):
                raise ValueError
            return value.decode("ascii")
        except (ValueError, OverflowError):
            raise NavStatusError("NAV TEST returned an unusable or expired token.") from None

    def send_one(self):
        with closing(sqlite3.connect(self.db, timeout=20)) as db:
            with db:
                db.execute("BEGIN IMMEDIATE")
                if self.existing(db):
                    return {"state": "One attempt is recorded. Read its status."}
                token = self.token()
                request_id = secrets.token_hex(15)
                data = base64.b64encode(self.raw).decode("ascii")
                index_hash = hashlib.sha3_512(("CREATE" + data).encode("ascii")).hexdigest().upper()
                root = self.client.envelope("manageInvoice", request_id, datetime.now(timezone.utc), index_hash)
                ET.SubElement(root, "exchangeToken").text = token
                operations = ET.SubElement(root, "invoiceOperations")
                ET.SubElement(operations, "compressedContent").text = "false"
                item = ET.SubElement(operations, "invoiceOperation")
                ET.SubElement(item, "index").text = "1"
                ET.SubElement(item, "invoiceOperation").text = "CREATE"
                ET.SubElement(item, "invoiceData").text = data
                body = ET.tostring(root, encoding="utf-8", xml_declaration=True)
                db.execute("INSERT INTO attempt VALUES (1, ?, ?, NULL)", (self.digest, request_id))
            try:
                result = self.client.exchange("manageInvoice", body, request_id)
                transaction = scalar(result, "a:transactionId")
                if not TX.fullmatch(transaction):
                    raise NavStatusError
            except NavStatusError:
                return {"state": "Outcome unconfirmed. Compare the original with the taxpayer's TEST records."}
            with db:
                db.execute("UPDATE attempt SET transaction_id=? WHERE slot=1", (transaction,))
        return {"state": "NAV TEST assigned a transaction. Read its status to match the original report."}

    def selected_reference(self):
        with closing(sqlite3.connect(self.db)) as db:
            row = self.existing(db)
        if row and row[1]:
            return f"{row[1]}|1|{self.digest}", True
        return None, bool(row)

    def reference_binding(self, reference):
        if reference == PILOT:
            reference, _ = self.selected_reference()
            if reference is None:
                raise ValueError("No confirmed NAV TEST transaction.")
        return self.client.reference_binding(reference)

    def status(self, reference):
        if reference == PILOT:
            reference, attempted = self.selected_reference()
            if reference is None:
                return {"state": "Outcome unconfirmed" if attempted else "Not submitted", "events": [], "environment": "test"}
        return self.client.status(reference)
