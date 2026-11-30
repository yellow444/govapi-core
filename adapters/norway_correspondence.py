"""One sender-authorized Altinn TT02 correspondence to a synthetic organization."""

import base64
from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
import json
from pathlib import Path
import re
import sqlite3
from urllib.parse import urlencode
from uuid import UUID, uuid4

from adapters.submission_status import SubmissionStatusError


HOST = "platform.tt02.altinn.no"
PATH = "/correspondence/api/v1/correspondence"
ALIAS = "my-tt02-message"
PILOT = "@altinn-correspondence-tt02"
KIND = "Altinn TT02 correspondence"
PUBLISHED = "Correspondence published"
ORG = "urn:altinn:organization:identifier-no:"
CONTENT = {"language": "en", "messageTitle": "GovAPI TT02 test", "messageSummary": "Synthetic test message",
           "messageBody": "This is a synthetic correspondence test. No action is required.", "attachments": []}
WITHHELD = {"language": "no", "messageTitle": "", "messageSummary": "", "messageBody": "", "attachments": []}
STATES = {"Initialized", "ReadyForPublish", "Published", "Fetched", "Read", "Replied", "Confirmed",
          "PurgedByRecipient", "PurgedByAltinn", "Archived", "Reserved", "Failed", "AttachmentsDownloaded", "Forwarded"}


def sender_token(token):
    # Altinn checks the signature. Locally check the calling mode so reads never use a recipient-only token.
    try:
        if not re.fullmatch(r"[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+", token):
            raise ValueError
        payload = token.split(".")[1]
        claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        if "altinn:correspondence.write" not in claims["scope"].split():
            raise ValueError
    except (KeyError, TypeError, ValueError, AttributeError):
        raise ValueError("Set GOVAPI_NO_TT02_TOKEN to a sender token with altinn:correspondence.write.") from None
    return token


def organization(number, synthetic=False):
    pattern = r"[23][0-9]{8}" if synthetic else r"[0-9]{9}"
    if not re.fullmatch(pattern, number):
        raise ValueError("Configure the TT02 owner and a controlled synthetic organization from Tenor.")
    total = sum(int(digit) * weight for digit, weight in zip(number, (3, 2, 7, 6, 5, 4, 3, 2, 1)))
    if total % 11:
        raise ValueError("The TT02 organization number failed its check digit.")
    return ORG + number


def exchange(token, method, path, payload=None):
    headers = {"Authorization": "Bearer " + token, "Accept": "application/json"}
    body = None
    if payload is not None:
        body = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"
    try:
        with closing(HTTPSConnection(HOST, timeout=7)) as conn:
            conn.request(method, path, body, headers)
            with conn.getresponse() as response:
                if response.status != 200:
                    raise SubmissionStatusError("The TT02 response could not confirm this message.")
                raw = response.read(512 * 1024 + 1)
        if len(raw) > 512 * 1024:
            raise ValueError
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError
        return data
    except (HTTPException, OSError, ValueError, RecursionError):
        raise SubmissionStatusError("Could not read a valid response from Altinn TT02.") from None


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9A-Fa-f-]{36}", value):
        raise ValueError
    parsed = UUID(value)
    if not parsed.int or str(parsed) != value.lower():
        raise ValueError
    return str(parsed)


class CorrespondencePilot:
    def __init__(self, directory, token, resource, owner, recipient, existing_reader=None):
        self.token = sender_token(token)
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,126}", resource) or "migratedcorrespondence" in resource:
            raise ValueError("Set GOVAPI_NO_TT02_RESOURCE to the service owner's TT02 Correspondence resource.")
        self.resource = resource
        self.owner = organization(owner)
        self.recipient = organization(recipient, synthetic=True)
        if self.owner == self.recipient:
            raise ValueError("Choose a separate synthetic recipient the operator controls.")
        self.existing_reader = existing_reader
        root = Path(directory).expanduser().resolve()
        self.db = root / "altinn-tt02.sqlite3"
        if (not root.is_dir() or any((p / ".git").exists() for p in (root, *root.parents))
                or self.db.resolve() != self.db):
            raise ValueError("Use an existing directory outside Git for the TT02 journal.")
        self.context = sha256(json.dumps([HOST, resource, self.owner, self.recipient, CONTENT],
                                         sort_keys=True).encode()).hexdigest()
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS message (slot INTEGER PRIMARY KEY CHECK(slot=1), "
                       "context TEXT NOT NULL, request_key TEXT NOT NULL, correspondence_id TEXT, published TEXT)")
            self._row(db)

    def _row(self, db):
        row = db.execute("SELECT context,request_key,correspondence_id,published FROM message WHERE slot=1").fetchone()
        if row and row[0] != self.context:
            raise ValueError("The local TT02 journal belongs to a different send configuration.")
        return row

    def send_one(self):
        key = str(uuid4())
        with closing(sqlite3.connect(self.db)) as db:
            with db:
                claimed = db.execute("INSERT OR IGNORE INTO message(slot,context,request_key) VALUES (1,?,?)",
                                     (self.context, key)).rowcount
                self._row(db)
            if not claimed:
                return {"state": "A send attempt is recorded. Check its status."}
            payload = {"correspondence": {"resourceId": self.resource, "sendersReference": "govapi-" + key,
                                          "content": CONTENT},
                       "recipients": [self.recipient], "existingAttachments": [], "idempotentKey": key}
            try:
                reply = exchange(self.token, "POST", PATH, payload)
                member, = reply["correspondences"]
                if member["recipient"] != self.recipient:
                    raise ValueError
                case = identifier(member["correspondenceId"])
                with db:
                    self._remember(db, key, case)
            except (ValueError, KeyError, TypeError, SubmissionStatusError):
                return {"state": "Outcome unknown. Check status to recover the original message."}
            return {"state": "Correspondence initialized"}

    def _remember(self, db, key, case):
        updated = db.execute("UPDATE message SET correspondence_id=? WHERE slot=1 AND context=? AND request_key=? "
                             "AND (correspondence_id IS NULL OR correspondence_id=?)", (case, self.context, key, case))
        if updated.rowcount != 1:
            raise SubmissionStatusError("The TT02 response conflicts with the original journal.")

    def archive_binding(self):
        try:
            with closing(sqlite3.connect(self.db.as_uri() + "?mode=ro", uri=True)) as db:
                row = self._row(db)
                if not row or not row[2]:
                    raise ValueError("The local TT02 journal has no matched message.")
                return sha256(f"no|{self.context}|{row[1]}|{row[2]}".encode()).hexdigest()
        except sqlite3.Error:
            raise ValueError("The TT02 journal could not be read.") from None

    def status(self, reference):
        if reference != PILOT:
            if self.existing_reader is None:
                raise ValueError("Unknown TT02 message reference.")
            return self.existing_reader.status(reference)
        result = {"kind": KIND, "environment": "test", "state": "Not sent", "events": []}
        with closing(sqlite3.connect(self.db)) as db:
            row = self._row(db)
            if row is None:
                return result
            _, key, case, previous = row
            try:
                if case is None:
                    query = urlencode({"resourceId": self.resource, "role": "Sender", "idempotentKey": key})
                    ids = exchange(self.token, "GET", PATH + "?" + query)["ids"]
                    if ids == []:
                        return {**result, "state": "Outcome unknown"}
                    if not isinstance(ids, list) or len(ids) != 1:
                        raise ValueError
                    case = identifier(ids[0])
                details = exchange(self.token, "GET", PATH + "/" + identifier(case) + "/details")
                if (identifier(details["correspondenceId"]) != case or details["resourceId"] != self.resource
                        or details["recipient"] != self.recipient or details["sender"] != self.owner
                        or details["sendersReference"] != "govapi-" + key or details["status"] not in STATES):
                    raise ValueError
                history = details["statusHistory"]
                if not isinstance(history, list):
                    raise ValueError
                marks = [x["statusChanged"] for x in history if x["status"] == "Published"]
                if len(marks) > 1 or not marks and (details["status"] == "Published" or previous is not None):
                    raise ValueError
                # The sender API deliberately maps hidden content to an empty Norwegian-language DTO after publication.
                content = details["content"]
                if content != CONTENT and not (marks and content == WITHHELD):
                    raise ValueError
                with db:
                    self._remember(db, key, case)
                    if marks:
                        when = datetime.fromisoformat(marks[0])
                        if when.utcoffset() is None:
                            raise ValueError
                        stamp = when.astimezone(timezone.utc).isoformat()
                        changed = db.execute("UPDATE message SET published=? WHERE slot=1 "
                                             "AND (published IS NULL OR published=?)", (stamp, stamp))
                        if changed.rowcount != 1:
                            raise ValueError
                        result["events"] = [{"type": PUBLISHED, "timestamp": stamp}]
            except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
                raise SubmissionStatusError("TT02 did not return the selected correspondence and its history.") from None
            return {**result, "state": details["status"], "binding": self.archive_binding()}
