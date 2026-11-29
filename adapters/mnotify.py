"""Moldova MNotify TEST send-once store and read-only status client."""

from http.client import HTTPSConnection, HTTPException
import json
import os
from pathlib import Path
import re
import ssl
from uuid import UUID

from adapters.submission_status import SubmissionStatusError


HOST = "mnotify.staging.egov.md"
PORT = 8443
PATH = "/api/Notification"
STATUSES = {"Pending", "Resolving", "Sending", "Sent", "Delivered", "Read", "Cancelling", "Cancelled", "Failed"}
ALIAS = re.compile(r"[a-z0-9][a-z0-9_-]{0,31}")
MAILBOX = re.compile(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
LIMIT = 256 * 1024


def _context(cert_file, key_file):
    context = ssl.create_default_context()
    context.load_cert_chain(certfile=cert_file, keyfile=key_file)
    return context


class MNotifyStatus:
    def __init__(self, cert_file, key_file, connection_factory=HTTPSConnection):
        self.context = _context(cert_file, key_file)
        self.connection_factory = connection_factory

    def status(self, notification_id):
        try:
            identifier = UUID(notification_id)
        except (ValueError, TypeError):
            raise ValueError("Use the MNotify notification UUID assigned to this TEST operation.") from None
        connection = self.connection_factory(HOST, PORT, timeout=12, context=self.context)
        try:
            connection.request("GET", f"{PATH}/{identifier}", headers={"Accept": "application/json"})
            with connection.getresponse() as response:
                if response.status != 200:
                    raise SubmissionStatusError("MNotify returned no usable TEST status.")
                raw = response.read(LIMIT + 1)
                if len(raw) > LIMIT:
                    raise SubmissionStatusError("MNotify returned an oversized response.")
                payload = json.loads(raw.decode("utf-8"))
            if UUID(str(payload.get("id"))) != identifier or payload.get("status") not in STATUSES:
                raise SubmissionStatusError("MNotify returned an uncorrelated TEST status.")
            return {"state": payload["status"], "events": []}
        except SubmissionStatusError:
            raise
        except (OSError, HTTPException, AttributeError, KeyError, TypeError, ValueError, UnicodeError):
            raise SubmissionStatusError("MNotify returned no usable TEST status.") from None
        finally:
            connection.close()


class MNotifyTestStore:
    """One explicit synthetic Email send to a fixed local TEST mailbox."""

    def __init__(self, directory, mailbox, cert_file, key_file, connection_factory=HTTPSConnection):
        self.root = Path(directory).expanduser().resolve()
        if not self.root.is_dir() or self.root.is_relative_to(Path(__file__).resolve().parents[1]):
            raise ValueError("Set the MNotify operation directory outside the checkout.")
        if mailbox is not None and not MAILBOX.fullmatch(mailbox):
            raise ValueError("Set one operator-owned TEST mailbox email address.")
        self.mailbox = mailbox
        self.status_client = MNotifyStatus(cert_file, key_file, connection_factory)
        self.connection_factory = connection_factory

    def _path(self, alias):
        if not ALIAS.fullmatch(alias):
            raise ValueError("Use a local MNotify operation alias.")
        return self.root / f"{alias}.json"

    def status(self, alias):
        try:
            path = self._path(alias)
            # A reservation survives a timeout or crash. A fully written sibling
            # receipt also survives an interrupted final rename.
            pending = path.with_suffix(".json.pending")
            saved = pending if pending.is_file() else path
            try:
                record = json.loads(saved.read_text(encoding="utf-8-sig"))
            except json.JSONDecodeError:
                return {"state": "Outcome unknown", "events": []}
            if not isinstance(record, dict):
                raise SubmissionStatusError("The local MNotify record is invalid.")
            if record.get("alias") != alias:
                raise SubmissionStatusError("The MNotify operation alias did not match.")
            if not record.get("notification_id"):
                return {"state": "Outcome unknown", "events": []}
            return self.status_client.status(record["notification_id"])
        except SubmissionStatusError:
            raise
        except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError):
            raise SubmissionStatusError("The local MNotify TEST operation is unavailable.") from None

    def send_one(self, alias):
        if self.mailbox is None:
            raise SubmissionStatusError("MNotify TEST send is disabled without a fixed local mailbox.")
        path = self._path(alias)
        try:
            with path.open("x", encoding="utf-8") as handle:
                json.dump({"alias": alias, "state": "pending"}, handle)
        except FileExistsError:
            return self.status(alias)
        payload = {
            "subject": {"ro": "Notificare de test GovAPI", "en": "GovAPI test notification"},
            "body": {"ro": "Notificare sintetica de test.", "en": "Synthetic TEST notification."},
            "bodyShort": {"ro": "Mesaj de test.", "en": "Synthetic TEST."},
            "priority": "Low",
            "recipients": [{"value": self.mailbox, "type": "Email"}],
        }
        try:
            connection = self.connection_factory(HOST, PORT, timeout=12, context=self.status_client.context)
            try:
                connection.request("POST", PATH, body=json.dumps(payload).encode("utf-8"),
                                   headers={"Accept": "application/json", "Content-Type": "application/json"})
                with connection.getresponse() as response:
                    if response.status not in (200, 201):
                        raise SubmissionStatusError("MNotify TEST did not accept the synthetic notification.")
                    raw = response.read(LIMIT + 1)
                    if len(raw) > LIMIT:
                        raise SubmissionStatusError("MNotify returned an oversized acceptance response.")
                    response_text = raw.decode("utf-8").strip()
                    if response_text.startswith(('"', '{')):
                        result = json.loads(response_text)
                        response_text = result.get("id", result.get("notificationId")) if isinstance(result, dict) else result
                    identifier = UUID(str(response_text))
            finally:
                connection.close()
            replacement = path.with_suffix(path.suffix + ".pending")
            with replacement.open("x", encoding="utf-8") as handle:
                json.dump({"alias": alias, "state": "pending", "notification_id": str(identifier)}, handle)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(replacement, path)
            return self.status_client.status(str(identifier))
        except (OSError, HTTPException, ValueError, TypeError, SubmissionStatusError):
            return {"state": "Outcome unknown", "events": []}
