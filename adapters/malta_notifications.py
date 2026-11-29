"""Read a single outbound message's delivery report from MITA."""

from base64 import b64encode
import hashlib
import hmac
import re
import time
from urllib.parse import quote
from uuid import UUID, uuid4

from adapters.submission_status import SubmissionStatusError, get_json


HOST = "notifications-api.gov.mt"
STATES = {
    "100": "Accepted by platform", "105": "Sent to broker", "110": "Enroute",
    "112": "Accepted by operator", "115": "Delivered", "120": "Undelivered",
    "125": "Expired", "130": "Failed", "135": "Invalid address", "140": "Rejected",
    "145": "Unknown", "150": "System error", "160": "Acknowledged",
    "170": "No connection", "180": "Message queue full",
}


class MaltaNotifications:
    def __init__(self, key, secret):
        if not re.fullmatch(r"[A-Za-z0-9_-]+", key) or not secret.isascii() or not secret.isprintable():
            raise ValueError("Use the current API key and secret issued by MITA.")
        self.key = key
        self.secret = secret.encode("ascii")

    def status(self, reference):
        message_id = str(UUID(reference))
        if message_id != reference.lower():
            raise ValueError("Use the UUID of a message sent by this service.")
        path = "/api/v1/messages/" + message_id
        url = quote("https://" + HOST + path, safe="").lower()
        timestamp = str(int(time.time()))
        nonce = uuid4().hex
        digest = b64encode(hashlib.sha256(b"").digest()).decode("ascii")
        signing_input = "\n".join((self.key, "GET", url, timestamp, nonce, digest))
        mac = b64encode(hmac.digest(self.secret, signing_input.encode("ascii"), "sha256")).decode("ascii")
        auth = f'SMG-V1-HMAC-SHA256 id="{self.key}", ts="{timestamp}", nonce="{nonce}", mac="{mac}"'
        report = get_json(HOST, path, api_key=auth, api_key_header="Authorization")
        returned_id = report.get("MessageId")
        code = report.get("MessageStatus")
        if not isinstance(returned_id, str) or returned_id.lower() != message_id:
            raise SubmissionStatusError("MITA returned a different message.")
        if type(code) not in (str, int) or str(code) not in STATES:
            raise SubmissionStatusError("Unknown MITA delivery report status.")
        return {"state": STATES[str(code)], "events": []}
