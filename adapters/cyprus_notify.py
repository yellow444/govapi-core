"""Send one controlled email to CY Notify TEST and read its saved synchronous response."""

from base64 import b64encode
from contextlib import closing
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
import json
from pathlib import Path
import re
import secrets
import sqlite3


HOST = "cynotify.aztest.cyprus.gov.cy"
PORT = 8444
PATH = "/api/v1.0/notification/simple-message"
ALIAS = "my-cy-test-email"
PILOT = "@cy-notify-test"
KIND = "CY Notify TEST email request"
SOURCE = "CY Notify TEST · local submission journal"
ACCEPTED = "Email request accepted by CY Notify TEST"
UNKNOWN = "Email request outcome unconfirmed"
NO_ID = "Gateway reported HTTP 200 without a message identifier"
INCOMPLETE = "Gateway returned HTTP 200 with an incomplete receipt"
REJECTED = "Gateway rejected the email request"
NOT_SENT = "Not submitted"
SUBJECT = "GovAPI TEST email"
BODY = "This synthetic email checks the department's CY Notify TEST connection. No action is required."


def mailbox(value):
    atom = r"[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+"
    label = r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
    if not isinstance(value, str) or len(value) > 254:
        raise ValueError("Configure one controlled TEST mailbox.")
    local, sep, domain = value.partition("@")
    if (not sep or len(local) > 64 or not re.fullmatch(atom + r"(?:\." + atom + ")*", local)
            or not re.fullmatch(label + r"(?:\." + label + ")+", domain)):
        raise ValueError("Configure one controlled TEST mailbox.")
    return local + "@" + domain.lower()


def unique_json(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Ambiguous response.")
    return obj


def submit(account, password, recipient):
    payload = {"Body": BODY, "Subject": SUBJECT, "Channel": "eMail", "Recipients": [recipient]}
    token = b64encode(f"{account}:{password}".encode("ascii")).decode("ascii")
    headers = {"Authorization": "Basic " + token, "Content-Type": "application/json", "Accept": "application/json"}
    with closing(HTTPSConnection(HOST, PORT, timeout=12)) as client:
        client.request("POST", PATH, json.dumps(payload).encode("utf-8"), headers)
        with client.getresponse() as reply:
            code = reply.status
            values = reply.headers.get_all("X-RequestID") or []
            request_id = values[0] if len(values) == 1 and re.fullmatch(r"[!-~]{1,128}", values[0]) else None
            if code != 200:
                return (REJECTED if code in (400, 401, 404) else UNKNOWN), code, request_id, None
            if reply.headers.get_content_type() != "application/json":
                return INCOMPLETE, code, request_id, None
            raw = reply.read(8193)
    try:
        if len(raw) > 8192:
            raise ValueError
        data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_json)
        if not isinstance(data, dict):
            raise ValueError
        if "MessageId" not in data:
            return (NO_ID if request_id else INCOMPLETE), code, request_id, None
        message_id = data["MessageId"]
        if not isinstance(message_id, str) or not re.fullmatch(r"[A-Za-z0-9]{1,20}", message_id):
            raise ValueError
    except (UnicodeError, ValueError):
        return INCOMPLETE, code, request_id, None
    return (ACCEPTED if request_id else INCOMPLETE), code, request_id, message_id


class CyprusNotifyPilot:
    def __init__(self, directory, account, password, recipient):
        if not account or not re.fullmatch(r"[!-9;-~]{1,128}", account):
            raise ValueError("Configure the department's CY Notify TEST notification account.")
        if password and (not password.isascii() or not password.isprintable() or len(password) > 1024):
            raise ValueError("Configure a valid CY Notify TEST account password.")
        self.account, self.password, self.recipient = account, password, mailbox(recipient)
        scope = json.dumps([HOST, PORT, account, self.recipient, SUBJECT, BODY]).encode()
        self.scope = sha256(scope).hexdigest()
        root = Path(directory).expanduser().resolve()
        self.db = root / "cy-notify-test.sqlite3"
        if (not root.is_dir() or any((p / ".git").exists() for p in (root, *root.parents))
                or self.db.resolve() != self.db or self.db.exists() and not self.db.is_file()):
            raise ValueError("Use a private CY Notify journal directory outside Git.")
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS attempt (slot INTEGER PRIMARY KEY CHECK(slot=1), scope TEXT NOT NULL, "
                       "binding TEXT NOT NULL, state TEXT NOT NULL, http_code INTEGER, request_id TEXT, message_id TEXT)")
            self.existing(db)

    def existing(self, db):
        row = db.execute("SELECT scope, binding, state FROM attempt WHERE slot=1").fetchone()
        if row and row[0] != self.scope:
            raise ValueError("This journal belongs to another CY Notify account, recipient or payload.")
        return row

    def send_one(self):
        if not self.password:
            raise ValueError("Sending requires the TEST notification account password.")
        with closing(sqlite3.connect(self.db)) as db:
            with db:
                db.execute("BEGIN IMMEDIATE")
                row = self.existing(db)
                if row:
                    return {"state": row[2]}
                db.execute("INSERT INTO attempt(slot,scope,binding,state) VALUES (1,?,?,?)",
                           (self.scope, secrets.token_hex(32), UNKNOWN))
            try:
                result = submit(self.account, self.password, self.recipient)
            except (OSError, HTTPException):
                return {"state": UNKNOWN}
            with db:
                db.execute("UPDATE attempt SET state=?, http_code=?, request_id=?, message_id=? WHERE slot=1", result)
        return {"state": result[0]}

    def status(self, reference):
        if reference != PILOT:
            raise ValueError("Choose the fixed alias of the CY Notify TEST email.")
        with closing(sqlite3.connect(self.db)) as db:
            row = self.existing(db)
        result = {"state": row[2] if row else NOT_SENT, "source": SOURCE, "environment": "test", "events": []}
        if row and row[2] == ACCEPTED:
            result["binding"] = row[1]
        return result

    def archive_binding(self):
        value = self.status(PILOT).get("binding")
        if not value:
            raise ValueError("The CY Notify journal has no accepted receipt for this archive.")
        return value
