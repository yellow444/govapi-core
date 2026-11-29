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
# Public destination published by DIA for the Registry of Contracts in ISDS TEST.
REGISTRY_TEST_BOX = "avbq58e"
MESSAGE_ID = r"[1-9][0-9]{0,19}"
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


REGISTRY_REPLY_EVENT = "Registry reply reached mailbox"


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
        if not isinstance(reference, str):
            raise ValueError("Use an ISDS TEST reference.")
        pair = re.fullmatch(rf"registry:({MESSAGE_ID})/({MESSAGE_ID})", reference)
        if not pair and not re.fullmatch(MESSAGE_ID, reference):
            raise ValueError("Use a sent-message ID or a registry request and reply pair.")
        if pair and pair[1] == pair[2]:
            raise ValueError("The request and reply must be different ISDS messages.")
        try:
            if pair:
                sent = self._delivery(pair[1])
                if sent.findtext("isds:dmDm/isds:dbIDRecipient", namespaces=NS) != REGISTRY_TEST_BOX:
                    raise IsdsStatusError("The request was not sent to the TEST Registry.")
                return _registry_reply(sent, self._delivery(pair[2]), pair[1])
            return _delivery_status(self._delivery(reference))
        except (OSError, HTTPException, ValueError, KeyError, OverflowError, ElementTree.ParseError):
            raise IsdsStatusError("ISDS TEST returned unavailable or invalid delivery metadata.") from None

    def _delivery(self, reference):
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
        with closing(HTTPSConnection(HOST, timeout=15)) as connection:
            connection.request("POST", ENDPOINT, body=body, headers=headers)
            with connection.getresponse() as response:
                if response.status in (401, 403):
                    raise IsdsStatusError("ISDS TEST denied the delivery status request.")
                if response.status != 200:
                    raise IsdsStatusError("ISDS TEST could not return the delivery status.")
                raw = response.read(MAX_RESPONSE + 1)
        return _parse_delivery(raw, reference)


def _parse_delivery(raw: bytes, reference: str) -> ElementTree.Element:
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
    return delivery


def _registry_reply(sent, reply, request_id):
    sender = sent.findtext("isds:dmDm/isds:dbIDSender", namespaces=NS)
    if (not sender or sender == REGISTRY_TEST_BOX
            or reply.findtext("isds:dmDm/isds:dbIDSender", namespaces=NS) != REGISTRY_TEST_BOX
            or reply.findtext("isds:dmDm/isds:dbIDRecipient", namespaces=NS) != sender
            or reply.findtext("isds:dmDm/isds:dmSenderRefNumber", namespaces=NS) != request_id):
        raise IsdsStatusError("The TEST Registry reply does not match this request and sender.")
    events = []
    raw_time = reply.findtext("isds:dmDeliveryTime", namespaces=NS)
    if raw_time:
        timestamp = datetime.fromisoformat(raw_time)
        if timestamp.utcoffset() is None:
            raise ValueError("Missing registry delivery time zone.")
        events.append({"type": REGISTRY_REPLY_EVENT,
                       "timestamp": timestamp.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")})
    return {"state": "Registry reply matched", "events": events}


def _delivery_status(delivery):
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
