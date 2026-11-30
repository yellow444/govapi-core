"""Read sender-side message states from App IO and the Suomi.fi Messages QA event stream."""

from datetime import datetime, timezone
import re
from threading import Lock
from urllib.parse import urlencode

from adapters.submission_status import SubmissionStatusError, bearer_token, get_json


def app_io_key(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", value):
        raise ValueError("Use the subscription key of your App IO test service.")
    return value


class AppIoMessages:
    STATES = ("ACCEPTED", "THROTTLED", "FAILED", "PROCESSED", "REJECTED")

    def __init__(self, key):
        self.key = app_io_key(key)

    def status(self, reference):
        match = re.fullmatch(r"([A-Z0-9]{16})/([a-zA-Z0-9_-]{1,96})", reference)
        if match is None:
            raise ValueError("Use a test recipient fiscal code and message ID separated by a slash.")
        fiscal_code, message_id = match.groups()
        payload = get_json("api.io.pagopa.it", f"/api/v1/messages/{fiscal_code}/{message_id}", api_key=self.key)
        message = payload.get("message")
        if not isinstance(message, dict) or message.get("id") != message_id or message.get("fiscal_code") != fiscal_code:
            raise SubmissionStatusError("App IO returned an unexpected message.")
        state = payload.get("status")
        if state not in self.STATES:
            raise SubmissionStatusError("Unknown App IO sending status.")
        return {"state": state, "events": []}


FI_OUTBOUND = (
    "Electronic message created", "Electronic message read", "Receipt confirmed",
    "Paper mail created", "Sent for printing and enveloping",
    "Posti: receipt confirmed", "Posti: returned to sender", "Posti: unresolved",
)


class SuomiMessagesQA:
    def __init__(self, token, service_id, references):
        self.token = bearer_token(token)
        self.service_id = service_id
        self.history = {}
        for reference in references:
            reference = reference.strip()
            if not re.fullmatch(r"[1-9][0-9]{0,18}", reference) or int(reference) >= 2**63:
                raise ValueError("Use a Suomi.fi QA messageId from a sent test message.")
            self.history[int(reference)] = {}
        self.cursor = ""
        self.lock = Lock()

    def record(self, event):
        if not isinstance(event, dict) or not isinstance(event.get("metadata"), dict):
            raise SubmissionStatusError("Invalid Suomi.fi event.")
        meta = event["metadata"]
        message_id = meta.get("messageId")
        if type(message_id) is not int or meta.get("serviceId") != self.service_id or message_id not in self.history:
            return
        kind = event.get("type")
        if kind == "Electronic message from end user":
            return
        if kind not in FI_OUTBOUND:
            raise SubmissionStatusError("Unknown Suomi.fi outbound event.")
        try:
            when = datetime.fromisoformat(event["eventTime"])
            if when.tzinfo is None:
                raise ValueError
            stamp = when.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
        except (KeyError, TypeError, ValueError, OverflowError):
            raise SubmissionStatusError("Invalid Suomi.fi event time.") from None
        self.history[message_id][(when, kind)] = {"type": kind, "timestamp": stamp}

    def status(self, reference):
        # Each GET has a client-supplied cursor. Keep only matching events and our cursor in memory.
        with self.lock:
            for _ in range(8):
                path = "/v2/events"
                if self.cursor:
                    path += "?" + urlencode({"continuationToken": self.cursor})
                page = get_json("api.messages-qa.suomi.fi", path, self.token, body_limit=4 * 1024 * 1024)
                events, cursor = page.get("events"), page.get("continuationToken")
                if not isinstance(events, list) or not isinstance(cursor, str):
                    raise SubmissionStatusError("Invalid Suomi.fi event page.")
                if not events:
                    self.cursor = cursor or self.cursor
                    history = self.history[int(reference)]
                    if not history:
                        raise SubmissionStatusError("No outbound event was observed for this message.")
                    ordered = sorted(history.values(), key=lambda item: datetime.fromisoformat(item["timestamp"]))
                    return {"state": ordered[-1]["type"], "events": ordered}
                if not cursor or cursor == self.cursor:
                    raise SubmissionStatusError("Suomi.fi returned a non-advancing cursor.")
                for event in events:
                    self.record(event)
                self.cursor = cursor
        raise SubmissionStatusError("More QA events remain. Repeat the lookup to resume from the local cursor.")
