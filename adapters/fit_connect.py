"""Local Germany TEST adapter and receipt store."""

from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
from uuid import UUID

EVENT_LABELS = {
    "Create": "Created", "Submit": "Submitted", "Notify": "Notified",
    "Forward": "Forwarded", "Accept": "Accepted", "Reject": "Rejected", "Delete": "Deleted",
}


class FitConnectError(Exception):
    pass


def reference(value):
    if not isinstance(value, str):
        raise ValueError("Expected a local application reference.")
    try:
        result = str(UUID(value))
    except ValueError:
        raise ValueError("Expected a local application reference.") from None
    if result != value:
        raise ValueError("Expected a local application reference.")
    return result


class TestAdapter:
    def __init__(self, dlls, state, api_version):
        self.dlls = {version: path.resolve() for version, path in dlls.items()}
        self.api_version = api_version
        self.state = state.resolve()
        root = Path(__file__).resolve().parents[1]
        if self.state.is_relative_to(root):
            raise ValueError("FIT-Connect state must be outside the Core checkout.")
        if not self.dlls[api_version].is_file():
            raise ValueError("Build the selected FIT-Connect TEST adapter before enabling it.")
        self.env = os.environ.copy()
        if any(not self.env.get(f"GOVAPI_FIT_{key}", "").strip()
               for key in ("CLIENT_ID", "CLIENT_SECRET", "SENDER_DESTINATION", "RECEIVER_DESTINATION")):
            raise ValueError("Set the four GOVAPI_FIT_* variables to enable FIT-Connect TEST.")
        sender = UUID(self.env["GOVAPI_FIT_SENDER_DESTINATION"])
        receiver = UUID(self.env["GOVAPI_FIT_RECEIVER_DESTINATION"])
        if not sender.int or not receiver.int or sender == receiver:
            raise ValueError("Configure separate sender and recipient TEST destinations.")
        self.state.parent.mkdir(parents=True, exist_ok=True)
        with closing(self.connect()) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS applications (
                reference TEXT PRIMARY KEY, fingerprint TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
                state TEXT NOT NULL, receipt TEXT
            )""")

    def connect(self):
        db = sqlite3.connect(self.state)
        db.row_factory = sqlite3.Row
        return db

    def bind_bell(self, organization):
        identity = "|".join(self.env[key].strip().lower() for key in (
            "GOVAPI_FIT_CLIENT_ID", "GOVAPI_FIT_SENDER_DESTINATION", "GOVAPI_FIT_RECEIVER_DESTINATION",
        ))
        context = hashlib.sha256(f"{organization}|{identity}".encode()).hexdigest()
        with closing(self.connect()) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS bell_scope (
                id INTEGER PRIMARY KEY CHECK (id = 1), context TEXT NOT NULL
            )""")
            db.execute("INSERT OR IGNORE INTO bell_scope VALUES (1, ?)", (context,))
            if db.execute("SELECT context FROM bell_scope WHERE id = 1").fetchone()[0] != context:
                raise ValueError("Use a separate FIT-Connect state database for this Bell organization or account.")

    def call(self, action, value):
        # Receipts written before versioning always came from the v2 adapter.
        version = value.get("apiVersion", 2) if action == "status" else self.api_version
        dll = self.dlls.get(version)
        if dll is None or not dll.is_file():
            raise FitConnectError("Build the FIT-Connect adapter matching the recorded API version.")
        try:
            result = subprocess.run(
                ["dotnet", str(dll), action], input=json.dumps(value), text=True,
                encoding="utf-8", capture_output=True,
                timeout=15 if action == "status" else 60, env=self.env,
                cwd=self.state.parent, check=True,
            )
            return json.loads(result.stdout)
        except (OSError, ValueError, subprocess.SubprocessError):
            raise FitConnectError("FIT-Connect TEST did not return a usable response.") from None

    def applications(self):
        with closing(self.connect()) as db:
            rows = db.execute(
                """SELECT reference, created_at, state FROM applications
                   ORDER BY rowid DESC LIMIT 25"""
            ).fetchall()
        return [dict(row) for row in rows]

    def recent_submissions(self):
        with closing(self.connect()) as db:
            rows = db.execute("""SELECT reference, receipt FROM applications
                WHERE receipt IS NOT NULL ORDER BY rowid DESC LIMIT 25""").fetchall()
        return [(row["reference"], json.loads(row["receipt"])) for row in rows]

    def send(self, request_id, message):
        ref = reference(request_id)
        if not isinstance(message, str) or not 1 <= len(message.strip()) <= 120:
            raise ValueError("Enter 1 to 120 characters of synthetic application text.")
        message = message.strip()
        fingerprint = hashlib.sha256(message.encode()).hexdigest()
        with closing(self.connect()) as db, db:
            insert = db.execute(
                """INSERT INTO applications(reference, fingerprint, state)
                   VALUES (?, ?, 'Pending confirmation') ON CONFLICT(reference) DO NOTHING""",
                (ref, fingerprint),
            )
            if not insert.rowcount:
                row = db.execute(
                    "SELECT fingerprint, state FROM applications WHERE reference = ?", (ref,),
                ).fetchone()
                if row["fingerprint"] != fingerprint:
                    raise ValueError("This local reference already belongs to another request.")
                return {"reference": ref, "state": row["state"]}

        try:
            receipt = self.call("send", {"message": message})
            if not isinstance(receipt, dict) or not all(receipt.get(key) for key in
                                                        ("caseId", "submissionId", "destinationId")):
                raise FitConnectError("The TEST receipt is incomplete.")
            receipt["apiVersion"] = self.api_version
        except FitConnectError:
            with closing(self.connect()) as db, db:
                db.execute("UPDATE applications SET state = 'Outcome unknown' WHERE reference = ?", (ref,))
            return {"reference": ref, "state": "Outcome unknown"}
        with closing(self.connect()) as db, db:
            db.execute("UPDATE applications SET state = 'Submitted', receipt = ? WHERE reference = ?",
                       (json.dumps(receipt), ref))
        return {"reference": ref, "state": "Submitted"}

    def status(self, request_id):
        ref = reference(request_id)
        with closing(self.connect()) as db:
            row = db.execute(
                "SELECT state, receipt FROM applications WHERE reference = ?", (ref,),
            ).fetchone()
        if row is None:
            raise KeyError(ref)
        if not row["receipt"]:
            return {"state": row["state"], "events": []}
        events = self.call("status", json.loads(row["receipt"]))
        state = row["state"]
        for event in reversed(events):
            if event["type"] in EVENT_LABELS:
                state = EVENT_LABELS[event["type"]]
                break
        return {"state": state, "events": events}
