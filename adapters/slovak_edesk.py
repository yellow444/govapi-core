"""Match one eDesk delivery notice to its consignment through a local slovensko.sk API gateway."""

from contextlib import closing
from datetime import datetime, timezone
from http.client import HTTPConnection, HTTPException
import json
from pathlib import Path
import re
import time
from uuid import UUID, uuid4

from adapters.notify_status import jwt_part
from adapters.submission_status import SubmissionStatusError


NOTICE_RECEIVED = "Delivery notice received"


class EdeskNotice:
    def __init__(self, port, subject, key_path):
        from cryptography.exceptions import UnsupportedAlgorithm
        from cryptography.hazmat.primitives.serialization import load_pem_private_key
        from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey

        if not re.fullmatch(r"[1-9][0-9]{0,4}", port) or int(port) > 65535:
            raise ValueError("Use a dedicated local gateway port.")
        if not 1 <= len(subject) <= 255 or not subject.isprintable():
            raise ValueError("Use the registered gateway certificate identifier.")
        key = Path(key_path)
        if not key.is_absolute() or key.resolve().is_relative_to(Path(__file__).resolve().parents[1]):
            raise ValueError("Store the gateway's client signing key outside the Core repository.")
        try:
            with key.open("rb") as source:
                pem = source.read(32769)
            if len(pem) > 32768:
                raise ValueError
            self.key = load_pem_private_key(pem, password=None)
        except (OSError, TypeError, ValueError, UnsupportedAlgorithm):
            raise ValueError("Could not load the local gateway's client signing key.") from None
        if not isinstance(self.key, RSAPrivateKey) or self.key.key_size < 2048:
            raise ValueError("Use an RSA gateway client signing key of at least 2048 bits.")
        self.port = int(port)
        self.subject = subject

    def _authorization(self):
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.asymmetric import padding

        claims = {"sub": self.subject, "exp": int(time.time()) + 60, "jti": uuid4().hex}
        unsigned = b".".join((jwt_part(b'{"alg":"RS256"}'), jwt_part(json.dumps(claims).encode())))
        signature = self.key.sign(unsigned, padding.PKCS1v15(), hashes.SHA256())
        return "Bearer " + (unsigned + b"." + jwt_part(signature)).decode("ascii")

    def status(self, reference):
        notice_id, _, consignment = reference.partition("/")
        if (not re.fullmatch(r"[1-9][0-9]{0,18}", notice_id)
                or not re.fullmatch(r"[0-9a-fA-F-]{36}", consignment)
                or str(UUID(consignment)) != consignment.lower() or not UUID(consignment).int):
            raise ValueError("Configure the notice's eDesk ID and the consignment's SKTalk UUID.")
        try:
            with closing(HTTPConnection("127.0.0.1", self.port, timeout=12)) as connection:
                connection.request("GET", f"/api/edesk/messages/{notice_id}",
                                   headers={"Authorization": self._authorization(), "Accept": "application/json"})
                with connection.getresponse() as response:
                    if response.status != 200:
                        raise SubmissionStatusError("The gateway could not return the delivery notice.")
                    raw = response.read(1024 * 1024 + 1)
            if len(raw) > 1024 * 1024:
                raise SubmissionStatusError("The gateway's notice exceeded the read limit.")
            message = json.loads(raw)
        except (OSError, HTTPException, ValueError, RecursionError):
            raise SubmissionStatusError("Could not read the eDesk gateway response.") from None
        if (not isinstance(message, dict) or type(message.get("id")) is not int
                or str(message["id"]) != notice_id or message.get("class") != "ED_DELIVERY_NOTIFICATION"
                or message.get("type") != "ED.DeliveryReportNotification" or message.get("parse_error") is not False):
            raise SubmissionStatusError("Expected the configured eDesk delivery notification.")
        notice = message.get("delivery_notification")
        shipment = notice.get("consignment") if isinstance(notice, dict) else None
        if (not isinstance(shipment, dict) or not isinstance(shipment.get("message_id"), str)
                or shipment["message_id"].lower() != consignment.lower()):
            raise SubmissionStatusError("The delivery notice does not match the expected consignment.")
        events = []
        if notice.get("received_at") is not None:
            try:
                stamp = datetime.fromisoformat(notice["received_at"])
                if stamp.utcoffset() is None:
                    raise ValueError
                observed = stamp.astimezone(timezone.utc).isoformat()
            except (ValueError, TypeError, OverflowError):
                raise SubmissionStatusError("Invalid eDesk notice timestamp.") from None
            events.append({"type": NOTICE_RECEIVED, "timestamp": observed})
        return {"state": "Delivery notice present", "events": events}
