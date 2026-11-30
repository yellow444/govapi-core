"""One sender-side SSeV TEST message to a preconfigured institution."""

from contextlib import closing
from datetime import datetime
from hashlib import sha256
from pathlib import Path
import re
import sqlite3
from uuid import UUID, uuid4

from adapters.bg_delivery import BulgarianDelivery, BulgarianDeliveryError


ALIAS = "my-ssev-test"
PILOT = "@ssev-message-pilot"
KIND = "SSeV TEST institutional message"
OPENED = "Opened by recipient"
STAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,7})?Z?")


def valid_stamp(value):
    if not isinstance(value, str) or not STAMP.fullmatch(value):
        return False
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return True


class SsevPilot(BulgarianDelivery):
    def __init__(self, thumbprint, directory, bulstat, subject):
        super().__init__(thumbprint)
        if (not re.fullmatch(r"[0-9]{9}(?:[0-9]{4})?", bulstat)
                or str(UUID(subject)) != subject or not UUID(subject).int):
            raise ValueError("Configure the controlled TEST institution's BULSTAT and electronic subject UUID.")
        self.bulstat, self.subject = bulstat, subject
        root = Path(directory).expanduser().resolve()
        self.db = root / "ssev-test.sqlite3"
        if (not root.is_dir() or self.db.resolve() != self.db
                or any((parent / ".git").exists() for parent in (root, *root.parents))):
            raise ValueError("Keep the SSeV TEST journal in an existing private directory outside Git.")
        self.context = sha256(f"bg|test|v1|{thumbprint.upper()}|{bulstat}|{subject}".encode()).hexdigest()
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS attempt (slot INTEGER PRIMARY KEY CHECK(slot=1), context TEXT NOT NULL, "
                       "nonce TEXT NOT NULL, message_id TEXT, opened TEXT)")
            self.existing(db)

    def existing(self, db):
        row = db.execute("SELECT context, nonce, message_id, opened FROM attempt WHERE slot=1").fetchone()
        if row and row[0] != self.context:
            raise ValueError("The SSeV journal is bound to another sender or recipient.")
        return row

    def send_one(self):
        seen = {"state": "An attempt is already recorded. Read its status."}
        with closing(sqlite3.connect(self.db)) as db:
            if self.existing(db):
                return seen
            if self.call("recipient", self.bulstat, self.subject) != "matched":
                raise BulgarianDeliveryError("The controlled recipient institution could not be confirmed.")
            nonce = uuid4().hex
            with db:
                db.execute("BEGIN IMMEDIATE")
                if self.existing(db):
                    return seen
                db.execute("INSERT INTO attempt(slot, context, nonce) VALUES (1, ?, ?)", (self.context, nonce))
            try:
                ident = self.call("send", self.bulstat, nonce)
                if not re.fullmatch(r"[1-9][0-9]{0,9}", ident) or int(ident) > 2147483647:
                    raise BulgarianDeliveryError
            except BulgarianDeliveryError:
                return {"state": "Send unconfirmed. Reconcile the sender's TEST mailbox before any further attempt."}
            with db:
                db.execute("UPDATE attempt SET message_id=? WHERE slot=1 AND context=? AND nonce=?", (ident, self.context, nonce))
        return {"state": "SSeV assigned a sent message ID. Read the TEST status."}

    def reference_binding(self, reference):
        with closing(sqlite3.connect(self.db)) as db:
            row = self.existing(db)
        if reference != PILOT or not row or not row[2]:
            raise ValueError("The SSeV TEST pilot has no confirmed message ID.")
        return sha256("|".join(row[:3]).encode()).hexdigest()

    def archived_opening(self):
        with closing(sqlite3.connect(self.db)) as db:
            row = self.existing(db)
            return row[3] if row else None

    def status(self, reference):
        if reference != PILOT:
            return super().status(reference)
        result = {"kind": KIND, "environment": "test", "events": []}
        with closing(sqlite3.connect(self.db)) as db:
            row = self.existing(db)
            if not row or not row[2]:
                return {**result, "state": "Send unconfirmed" if row else "Not sent"}
            reply = self.call("read", row[2], self.subject, row[1]).splitlines()
            if reply == ["Sent"]:
                if self.existing(db)[3] is not None:
                    raise BulgarianDeliveryError("The SSeV reply conflicts with the recorded opening.")
                return {**result, "state": "Sent"}
            if len(reply) != 2 or reply[0] != OPENED or not valid_stamp(reply[1]):
                raise BulgarianDeliveryError("The SSeV opening could not be verified.")
            with db:
                changed = db.execute("UPDATE attempt SET opened=? WHERE slot=1 AND context=? AND message_id=? "
                                     "AND (opened IS NULL OR opened=?)", (reply[1], self.context, row[2], reply[1]))
                if changed.rowcount != 1:
                    raise BulgarianDeliveryError("The SSeV opening conflicts with the recorded time.")
        return {**result, "state": OPENED, "opened_at": reply[1]}
