"""Reserve each stage of one synthetic invoice before an external write."""

from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import re
import secrets
import sqlite3

from adapters.submission_status import SubmissionStatusError


EMPTY = "Not submitted"
CREATE_UNKNOWN = "Create attempt reserved; outcome unconfirmed"
CREATED = "Create response received"
PENDING = "Selected synthetic sale pending confirmation"
UNVERIFIED = "Selected sale could not be verified as pending"
CONFIRM_UNKNOWN = "Confirmation attempt reserved; outcome unconfirmed"
CONFIRMED = "DGI confirmation security elements received"


class SingleTestSale:
    def open_journal(self, directory):
        root = Path(directory).expanduser().resolve()
        self.db = root / self.filename
        if (not root.is_dir() or any((p / ".git").exists() for p in (root, *root.parents))
                or self.db != self.db.resolve() or self.db.exists() and not self.db.is_file()):
            raise ValueError("Use a private invoice journal directory outside Git.")
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS sale (slot INTEGER PRIMARY KEY CHECK(slot=1), scope TEXT NOT NULL, "
                       "marker TEXT NOT NULL, stage TEXT NOT NULL, uid TEXT, receipt TEXT)")
            self.row(db)

    def row(self, db):
        db.row_factory = sqlite3.Row
        row = db.execute("SELECT * FROM sale WHERE slot=1").fetchone()
        if row and row["scope"] != self.scope:
            raise ValueError("This journal belongs to a different issuer, device or synthetic sale.")
        return row

    def prepare(self):
        self.account()

    def draft(self):
        with closing(sqlite3.connect(self.db)) as db:
            row = self.row(db)
            if row:
                return {"state": row["stage"]}
            self.prepare()
            marker = "GA" + secrets.token_hex(10)
            with db:
                db.execute("BEGIN IMMEDIATE")
                row = self.row(db)
                if row:
                    return {"state": row["stage"]}
                db.execute("INSERT INTO sale(slot,scope,marker,stage) VALUES(1,?,?,?)", (self.scope, marker, CREATE_UNKNOWN))
            try:
                uid = self.submit(marker)
            except SubmissionStatusError:
                return {"state": CREATE_UNKNOWN}
            if not isinstance(uid, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}", uid):
                return {"state": CREATE_UNKNOWN}
            with db:
                db.execute("UPDATE sale SET stage=?, uid=? WHERE slot=1", (CREATED, uid))
            return {"state": CREATED}

    def confirm(self):
        with closing(sqlite3.connect(self.db)) as db:
            row = self.row(db)
            if not row:
                raise ValueError("Create and check the synthetic sale first.")
            if row["stage"] != CREATED:
                return {"state": row["stage"]}
            if not self.pending(row):
                raise ValueError("The UID, issuer, device and synthetic sale must match before confirmation.")
            with db:
                claimed = db.execute("UPDATE sale SET stage=? WHERE slot=1 AND scope=? AND uid=? AND stage=?",
                                     (CONFIRM_UNKNOWN, self.scope, row["uid"], CREATED)).rowcount
            if not claimed:
                return {"state": self.row(db)["stage"]}
            try:
                receipt = self.finalize(row["uid"])
            except SubmissionStatusError:
                return {"state": CONFIRM_UNKNOWN}
            if not receipt:
                return {"state": CONFIRM_UNKNOWN}
            with db:
                db.execute("UPDATE sale SET stage=?, receipt=? WHERE slot=1",
                           (CONFIRMED, json.dumps(receipt)))
            return {"state": CONFIRMED}

    def status(self, reference):
        if reference != self.pilot:
            raise ValueError("Select the local synthetic TEST sale.")
        with closing(sqlite3.connect(self.db)) as db:
            row = self.row(db)
        state, source = (row["stage"] if row else EMPTY), self.journal_source
        if state == CREATED and self.token:
            state, source = (PENDING if self.pending(row) else UNVERIFIED), self.live_source
        return {"state": state, "kind": self.kind, "source": source, "environment": "test", "events": []}

    def archive_binding(self):
        with closing(sqlite3.connect(self.db)) as db:
            row = self.row(db)
        if not row or row["stage"] != CONFIRMED or not row["receipt"]:
            raise ValueError("The TEST invoice journal has no matched confirmation security elements.")
        return sha256(f"{self.scope}|{row['marker']}|{row['uid']}|{row['receipt']}".encode()).hexdigest()
