"""Send one standard message to PagoPA's documented sandbox citizen."""

from contextlib import closing
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
import json
from pathlib import Path
import re
import sqlite3

from adapters.message_status import AppIoMessages, app_io_key
from adapters.submission_status import SubmissionStatusError, get_json


HOST = "api.io.pagopa.it"
SANDBOX_RECIPIENT_SHA256 = "69c91b400de1b28c17fef445c0ab36b16f2b5b8df0b996448f9860895868371d"
ALIAS = "my-io-test"
PILOT = "@io-sandbox-pilot"
KIND = "App IO sandbox message"
CREATED = "Sandbox message created"
ULID = re.compile(r"[0-7][0-9A-HJKMNP-TV-Z]{25}")
CONTENT = {"subject": "GovAPI sandbox message",
           "markdown": "This synthetic message tests the App IO sandbox connection for one organization. No action is required."}


def sandbox_recipient(value):
    if (not isinstance(value, str) or not re.fullmatch(r"[0-9A-Z]{16}", value)
            or sha256(value.encode("ascii")).hexdigest() != SANDBOX_RECIPIENT_SHA256):
        raise ValueError("Set GOVAPI_IT_TEST_RECIPIENT to the synthetic citizen specified in PagoPA's sandbox guide.")
    return value


def submit(key, recipient):
    body = {"fiscal_code": sandbox_recipient(recipient), "content": CONTENT, "time_to_live": 3600}
    with closing(HTTPSConnection(HOST, timeout=12)) as conn:
        conn.request("POST", "/api/v1/messages", json.dumps(body).encode(),
                     {"Ocp-Apim-Subscription-Key": key, "Content-Type": "application/json", "Accept": "application/json"})
        with conn.getresponse() as reply:
            if reply.status != 201:
                raise SubmissionStatusError("No confirmed App IO message creation.")
            raw = reply.read(4097)
    if len(raw) > 4096:
        raise SubmissionStatusError("Unexpected creation response.")
    result = json.loads(raw)
    identifier = result.get("id") if isinstance(result, dict) else None
    if not isinstance(identifier, str) or not ULID.fullmatch(identifier):
        raise SubmissionStatusError("Missing sandbox message identifier.")
    return identifier


class AppIoPilot:
    def __init__(self, key, service, directory, recipient, existing_reader=None):
        self.recipient = sandbox_recipient(recipient)
        self.key = app_io_key(key)
        if not ULID.fullmatch(service):
            raise ValueError("Set GOVAPI_IT_SANDBOX_SERVICE to the service ID assigned to your sandbox key.")
        self.service, self.existing_reader = service, existing_reader
        root = Path(directory).expanduser().resolve()
        if not root.is_dir() or any((p / ".git").exists() for p in (root, *root.parents)):
            raise ValueError("Use an existing directory outside Git for the App IO sandbox journal.")
        self.db = root / "io-sandbox.sqlite3"
        if self.db.resolve() != self.db:
            raise ValueError("Keep the App IO journal inside its operator directory.")
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS message (slot INTEGER PRIMARY KEY CHECK(slot=1), "
                       "service TEXT NOT NULL, message_id TEXT, created TEXT)")
            row = db.execute("SELECT service FROM message WHERE slot=1").fetchone()
            if row and row[0] != service:
                raise ValueError("This App IO journal belongs to a different service.")

    def send_one(self):
        with closing(sqlite3.connect(self.db)) as db:
            if db.execute("SELECT 1 FROM message WHERE slot=1").fetchone():
                return {"state": "A send attempt is recorded. Check its status."}
            profile = get_json(HOST, "/api/v1/profiles/" + self.recipient, api_key=self.key)
            if profile.get("sender_allowed") is not True:
                raise SubmissionStatusError("The sandbox profile has not enabled this sender.")
            with db:
                claimed = db.execute("INSERT OR IGNORE INTO message (slot,service) VALUES (1,?)", (self.service,)).rowcount
            if not claimed:
                return {"state": "A send attempt is recorded. Check its status."}
            try:
                identifier = submit(self.key, self.recipient)
            except (OSError, HTTPException, ValueError, RecursionError, SubmissionStatusError):
                return {"state": "Outcome unknown"}
            with db:
                db.execute("UPDATE message SET message_id=? WHERE slot=1", (identifier,))
            return {"state": "Message created"}

    def archive_binding(self):
        try:
            with closing(sqlite3.connect(self.db.as_uri() + "?mode=ro", uri=True)) as db:
                row = db.execute("SELECT message_id FROM message WHERE slot=1 AND service=?", (self.service,)).fetchone()
        except sqlite3.Error:
            raise ValueError("The local App IO journal could not be read.") from None
        if not row or not isinstance(row[0], str) or not ULID.fullmatch(row[0]):
            raise ValueError("The App IO journal has no matched message.")
        return sha256(f"it|{self.service}|{self.recipient}|{row[0]}".encode()).hexdigest()

    def status(self, reference):
        if reference != PILOT:
            if self.existing_reader is None:
                raise ValueError("Unknown App IO reference.")
            return self.existing_reader.status(reference)
        result = {"kind": KIND, "environment": "test", "events": [], "state": "Not sent"}
        with closing(sqlite3.connect(self.db)) as db:
            row = db.execute("SELECT service,message_id FROM message WHERE slot=1").fetchone()
            if not row:
                return result
            if row[0] != self.service:
                raise SubmissionStatusError("This journal belongs to another App IO service.")
            if row[1] is None:
                return {**result, "state": "Outcome unknown"}
            binding = self.archive_binding()
            reply = get_json(HOST, f"/api/v1/messages/{self.recipient}/{row[1]}", api_key=self.key)
            try:
                msg = reply["message"]
                if (msg["id"] != row[1] or msg["fiscal_code"] != self.recipient or msg["sender_service_id"] != self.service
                        or msg["content"] != CONTENT or reply["status"] not in AppIoMessages.STATES):
                    raise ValueError
                stamp = datetime.fromisoformat(msg["created_at"])
                if stamp.utcoffset() != timedelta(0):
                    raise ValueError
                created = stamp.astimezone(timezone.utc).isoformat()
                with db:
                    db.execute("UPDATE message SET created=COALESCE(created,?) WHERE slot=1", (created,))
                    if db.execute("SELECT created FROM message WHERE slot=1").fetchone()[0] != created:
                        raise ValueError
            except (ValueError, KeyError, TypeError, OverflowError):
                raise SubmissionStatusError("The sandbox did not return the selected message and its creation time.") from None
        return {**result, "state": reply["status"], "binding": binding,
                "events": [{"type": CREATED, "timestamp": created}]}
