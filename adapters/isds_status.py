"""Read delivery metadata for a known message in Czech ISDS TEST."""

from base64 import b64encode
from contextlib import closing
from datetime import datetime, timezone
from http.client import HTTPException, HTTPSConnection
import re
from xml.etree import ElementTree


HOST = "ws1.czebox.cz"
ENDPOINT = "/DS/dx"
SOAP = "http://schemas.xmlsoap.org/soap/envelope/"
ISDS = "http://isds.czechpoint.cz/v20"
NS = {"soap": SOAP, "isds": ISDS}
MAX_RESPONSE = 262_144
STATES = {
    "1": "Submitted",
    "2": "Timestamped",
    "3": "Rejected by virus scan",
    "4": "Available in recipient mailbox",
    "5": "Deemed delivered",
    "6": "Delivered on sign-in",
    "7": "Downloaded",
    "8": "Undeliverable",
    "9": "Content removed",
    "10": "Archived in Data Vault",
}
EVENT_TYPES = {
    "EV0": "Submitted",
    "EV1": "Delivered on sign-in",
    "EV11": "Delivered on sign-in",
    "EV12": "Delivered on sign-in",
    "EV13": "Delivered on sign-in",
    "EV2": "Deemed delivered",
    "EV3": "Undeliverable",
    "EV4": "Delivered by recipient confirmation",
    "EV5": "Available in recipient mailbox",
    "EV6": "Deemed delivered without an eligible recipient user",
    "EV8": "Rejected by virus scan",
}


class IsdsStatusError(Exception):
    """ISDS TEST did not return accessible delivery metadata."""


class IsdsTestStatus:
    def __init__(self, username: str, password: str):
        if (not isinstance(username, str) or not username or ":" in username
                or not isinstance(password, str) or not password
                or re.search(r"[\x00-\x1f\x7f]", username + password)):
            raise ValueError("Configure an ISDS TEST username and password.")
        self._authorization = "Basic " + b64encode(f"{username}:{password}".encode()).decode("ascii")

    def status(self, reference: str) -> dict:
        if not isinstance(reference, str) or not re.fullmatch(r"[1-9][0-9]{0,19}", reference):
            raise ValueError("Enter a valid numeric ISDS TEST sent-message ID.")
        body = (
            f'<soap:Envelope xmlns:soap="{SOAP}" xmlns:isds="{ISDS}"><soap:Body>'
            f"<isds:GetDeliveryInfo><isds:dmID>{reference}</isds:dmID></isds:GetDeliveryInfo>"
            "</soap:Body></soap:Envelope>"
        )
        headers = {
            "Content-Type": "text/xml; charset=utf-8",
            "SOAPAction": '""',
            "Authorization": self._authorization,
        }
        try:
            with closing(HTTPSConnection(HOST, timeout=15)) as connection:
                connection.request("POST", ENDPOINT, body=body, headers=headers)
                with connection.getresponse() as response:
                    if response.status in (401, 403):
                        raise IsdsStatusError("ISDS TEST denied the delivery status request.")
                    if response.status != 200:
                        raise IsdsStatusError("ISDS TEST could not return the delivery status.")
                    raw = response.read(MAX_RESPONSE + 1)
            return _parse_delivery(raw, reference)
        except (OSError, HTTPException, ValueError, KeyError, OverflowError, ElementTree.ParseError):
            raise IsdsStatusError("ISDS TEST returned unavailable or invalid delivery metadata.") from None


def _parse_delivery(raw: bytes, reference: str) -> dict:
    if len(raw) > MAX_RESPONSE:
        raise ValueError("Oversized SOAP response.")
    xml = raw.decode("utf-8")
    if "<!DOCTYPE" in xml or "<!ENTITY" in xml or "\x00" in xml:
        raise ValueError("Unsupported SOAP declaration.")
    envelope = ElementTree.fromstring(xml)
    result = envelope.find("soap:Body/isds:GetDeliveryInfoResponse", NS)
    if result is None or result.findtext("isds:dmStatus/isds:dmStatusCode", namespaces=NS) != "0000":
        raise IsdsStatusError("ISDS TEST did not return accessible delivery metadata.")
    delivery = result.find("isds:dmDelivery", NS)
    if delivery is None or delivery.findtext("isds:dmDm/isds:dmID", namespaces=NS) != reference:
        raise ValueError("SOAP message ID does not match the request.")
    state = STATES[delivery.findtext("isds:dmMessageStatus", namespaces=NS)]
    milestones = []
    for event in delivery.findall("isds:dmEvents/isds:dmEvent", NS):
        times = event.findall("isds:dmEventTime", NS)
        descriptions = event.findall("isds:dmEventDescr", NS)
        for time, description in zip(times, descriptions, strict=True):
            prefix = re.match(r"^(EV[0-9]+):", description.text or "")
            if prefix is None or prefix[1] not in EVENT_TYPES or time.text is None:
                continue
            timestamp = datetime.fromisoformat(time.text)
            if timestamp.utcoffset() is None:
                raise ValueError("Missing delivery event time zone.")
            milestones.append((timestamp.astimezone(timezone.utc), EVENT_TYPES[prefix[1]]))
    events = [
        {"type": event_type, "timestamp": timestamp.isoformat().replace("+00:00", "Z")}
        for timestamp, event_type in sorted(milestones, key=lambda milestone: milestone[0])
    ]
    return {"state": state, "events": events}
