"""Read the delivery status of one authorized GOV.UK Notify or GC Notify message."""

import base64
from datetime import datetime, timezone
import hashlib
import hmac
from http.client import HTTPSConnection, HTTPException
import json
import re
import time
from uuid import UUID


class NotifyStatusError(Exception):
    pass


HOSTS = {"gb": "api.notifications.service.gov.uk", "ca": "api.notification.canada.ca"}
STATUSES = {
    "accepted", "cancelled", "created", "delivered", "failed", "pending", "pending-virus-check",
    "permanent-failure", "printed", "received", "returned-letter", "sending", "sent",
    "technical-failure", "temporary-failure",
    "validating", "validation-failed", "virus-scan-failed",
}


def jwt_part(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=")


class NotifyStatus:
    def __init__(self, country, api_key):
        self.country = country
        self.api_key = api_key.strip().removeprefix("ApiKey-v1 ") if country == "ca" else api_key.strip()
        if not re.fullmatch(r"[\x21-\x7e]+", self.api_key):
            raise ValueError("Configure a valid operator Notify API key.")
        if country == "gb":
            if len(self.api_key) < 73 or self.api_key[-37] != "-":
                raise ValueError("Configure a complete GOV.UK Notify API key.")
            self.service = str(UUID(self.api_key[-73:-37]))
            secret = self.api_key[-36:]
            UUID(secret)
            self.secret = secret.encode()

    def authorization(self):
        if self.country == "ca":
            return "ApiKey-v1 " + self.api_key
        claims = json.dumps({"iss": self.service, "iat": int(time.time())}, separators=(",", ":")).encode()
        unsigned = b".".join((jwt_part(b'{"alg":"HS256","typ":"JWT"}'), jwt_part(claims)))
        signature = hmac.new(self.secret, unsigned, hashlib.sha256).digest()
        return "Bearer " + b".".join((unsigned, jwt_part(signature))).decode()

    def status(self, reference):
        try:
            notification = str(UUID(reference))
        except ValueError:
            raise ValueError("The configured notification ID must be a UUID.") from None
        connection = HTTPSConnection(HOSTS[self.country], timeout=12)
        try:
            connection.request("GET", f"/v2/notifications/{notification}",
                               headers={"Authorization": self.authorization(),
                                        "Accept": "application/json", "User-Agent": "GovAPI-Hub"})
            response = connection.getresponse()
            if response.status != 200:
                raise NotifyStatusError(f"Notify returned HTTP {response.status} for this authorized lookup.")
            limit = 256 * 1024
            raw = response.read(limit + 1)
            if len(raw) > limit:
                raise NotifyStatusError("Notify returned an oversized response.")
            data = json.loads(raw)
            if UUID(data["id"]) != UUID(notification) or data["status"] not in STATUSES:
                raise ValueError("Unexpected notification response.")
            state = data["status"]
        except (OSError, HTTPException, KeyError, TypeError, ValueError):
            raise NotifyStatusError("Notify returned no usable delivery status.") from None
        finally:
            connection.close()
        events = []
        for field, kind in (("created_at", "Created"), ("sent_at", "Sent"), ("completed_at", state)):
            try:
                timestamp = datetime.fromisoformat(data.get(field) or "")
                if timestamp.tzinfo is not None:
                    events.append({"type": kind, "timestamp": timestamp.astimezone(timezone.utc).isoformat()})
            except (TypeError, ValueError):
                continue
        return {"state": state, "events": events}
