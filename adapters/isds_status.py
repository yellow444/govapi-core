"""Send a fixed synthetic ISDS TEST message and read authorized delivery metadata."""

from base64 import b64encode
from contextlib import closing
from datetime import datetime, timezone
from http.client import HTTPException, HTTPSConnection
import json
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from uuid import uuid4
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
CREATE_ENDPOINT = "/DS/dz"
TEST_OPERATION_LIMIT = 64 * 1024


class IsdsStatusError(Exception):
    """ISDS TEST did not return accessible delivery metadata."""


PILOT_REFERENCE = "isds-test-pilot"
PILOT_ALIAS = "my-test-message"
RESERVATION = "isds-reserved.json"
RECEIPT = "isds-created.json"


def operation_directory(path):
    root = Path(path).expanduser().resolve()
    if (root.is_relative_to(Path(__file__).resolve().parents[1])
            or any((folder / ".git").exists() for folder in (root, *root.parents))):
        raise ValueError("Keep the ISDS TEST operation outside Git checkouts.")
    return root


class IsdsTestSender:
    """Reserve the configured TEST pilot once before contacting ISDS."""

    def __init__(self, username, password, operation_dir, recipient):
        if not isinstance(recipient, str) or not re.fullmatch(r"[a-z0-9]{7}", recipient) or recipient == REGISTRY_TEST_BOX:
            raise ValueError("Configure your organization's own ISDS TEST recipient mailbox.")
        self.reader = IsdsTestStatus(username, password, operation_dir)
        self.root = self.reader.operation_dir
        self.root.mkdir(parents=True, exist_ok=True)
        self.recipient = recipient

    def status(self):
        return self.reader.status(PILOT_REFERENCE)

    def send_one(self, confirmed=False):
        if confirmed is not True:
            raise ValueError("Confirm the synthetic ISDS TEST operation.")
        if (self.root / RECEIPT).exists():
            return self.status()
        operation = uuid4().hex
        try:
            with (self.root / RESERVATION).open("x", encoding="utf-8") as stream:
                json.dump({"operation": operation, "recipient": self.recipient, "username": self.reader.username}, stream)
                stream.flush()
                os.fsync(stream.fileno())
        except FileExistsError:
            return self.status()
        try:
            response = _post_isds(CREATE_ENDPOINT, self.reader._authorization, _create_request(self.recipient, operation))
            message_id = _parse_create(response)
            with NamedTemporaryFile(mode="w", encoding="utf-8", delete=False, dir=self.root) as saved:
                json.dump({"operation": operation, "message_id": message_id}, saved)
                saved.flush()
                os.fsync(saved.fileno())
            os.replace(saved.name, self.root / RECEIPT)
        except (OSError, HTTPException, ValueError, IsdsStatusError, ElementTree.ParseError):
            return {"state": "Outcome unknown", "events": []}
        return {"state": "Submitted", "events": []}


def _create_request(recipient, operation):
    envelope = ElementTree.Element(f"{{{SOAP}}}Envelope")
    body = ElementTree.SubElement(envelope, f"{{{SOAP}}}Body")
    create = ElementTree.SubElement(body, f"{{{ISDS}}}CreateMessage")
    message = ElementTree.SubElement(create, f"{{{ISDS}}}dmEnvelope")
    # These fields are required in schema order, including the nullable fields.
    fields = (("dmSenderOrgUnit", None), ("dmSenderOrgUnitNum", None), ("dbIDRecipient", recipient),
              ("dmRecipientOrgUnit", None), ("dmRecipientOrgUnitNum", None), ("dmToHands", None),
              ("dmAnnotation", "GovAPI synthetic ISDS TEST message"), ("dmRecipientRefNumber", None),
              ("dmSenderRefNumber", operation), ("dmRecipientIdent", None), ("dmSenderIdent", None),
              ("dmLegalTitleLaw", None), ("dmLegalTitleYear", None), ("dmLegalTitleSect", None),
              ("dmLegalTitlePar", None), ("dmLegalTitlePoint", None), ("dmPersonalDelivery", "false"),
              ("dmAllowSubstDelivery", "true"))
    for name, value in fields:
        item = ElementTree.SubElement(message, f"{{{ISDS}}}{name}")
        if value is None:
            item.set("{http://www.w3.org/2001/XMLSchema-instance}nil", "true")
        else:
            item.text = value
    files = ElementTree.SubElement(create, f"{{{ISDS}}}dmFiles")
    attributes = {"dmMimeType": "text/plain", "dmFileMetaType": "main", "dmFileDescr": "govapi-test.txt"}
    file_node = ElementTree.SubElement(files, f"{{{ISDS}}}dmFile", attributes)
    content = ElementTree.SubElement(file_node, f"{{{ISDS}}}dmEncodedContent")
    content.text = b64encode(b"GovAPI synthetic ISDS TEST message.").decode("ascii")
    return ElementTree.tostring(envelope, encoding="utf-8", xml_declaration=True)


def _post_isds(endpoint, authorization, body):
    with closing(HTTPSConnection(HOST, timeout=15)) as connection:
        headers = {"Content-Type": "text/xml; charset=utf-8", "SOAPAction": '""', "Authorization": authorization}
        connection.request("POST", endpoint, body=body, headers=headers)
        with connection.getresponse() as response:
            if response.status != 200:
                raise IsdsStatusError("ISDS TEST returned no usable creation receipt.")
            return response.read(TEST_OPERATION_LIMIT + 1)


def _parse_create(raw):
    if len(raw) > TEST_OPERATION_LIMIT:
        raise ValueError("Oversized CreateMessage response.")
    xml = raw.decode("utf-8")
    if "<!DOCTYPE" in xml or "<!ENTITY" in xml or "\x00" in xml:
        raise ValueError("Unsupported SOAP declaration.")
    root = ElementTree.fromstring(xml)
    bodies = root.findall("soap:Body", NS)
    if root.tag != f"{{{SOAP}}}Envelope" or len(bodies) != 1 or len(bodies[0]) != 1:
        raise ValueError("Invalid ISDS response envelope.")
    response = bodies[0][0]
    ids = response.findall("isds:dmID", NS)
    status = response.findall("isds:dmStatus", NS)
    codes = status[0].findall("isds:dmStatusCode", NS) if len(status) == 1 else []
    if (response.tag != f"{{{ISDS}}}CreateMessageResponse" or len(codes) != 1 or codes[0].text != "0000"
            or len(ids) != 1 or not re.fullmatch(MESSAGE_ID, ids[0].text or "")):
        raise ValueError("CreateMessage did not return a single successful receipt.")
    return ids[0].text


class IsdsTestStatus:
    def __init__(self, username: str, password: str, operation_dir=None):
        if (not isinstance(username, str) or not username or ":" in username
                or not isinstance(password, str) or not password
                or re.search(r"[\x00-\x1f\x7f]", username + password)):
            raise ValueError("Configure an ISDS TEST username and password.")
        self.username = username
        self.operation_dir = operation_directory(operation_dir) if operation_dir else None
        self._authorization = "Basic " + b64encode(f"{username}:{password}".encode()).decode("ascii")

    def status(self, reference: str) -> dict:
        if not isinstance(reference, str):
            raise ValueError("Use an ISDS TEST reference.")
        if reference == PILOT_REFERENCE:
            return self._pilot_status()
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

    def _pilot_status(self):
        if self.operation_dir is None:
            raise IsdsStatusError("Configure the external ISDS TEST operation directory.")
        reserved = self.operation_dir / RESERVATION
        receipt = self.operation_dir / RECEIPT
        if not reserved.exists() and not receipt.exists():
            return {"state": "Not sent", "events": []}
        try:
            before = json.loads(reserved.read_text(encoding="utf-8"))
            after = json.loads(receipt.read_text(encoding="utf-8"))
        except (FileNotFoundError, ValueError):
            return {"state": "Outcome unknown", "events": []}
        except OSError:
            raise IsdsStatusError("Could not read the local ISDS operation.") from None
        if (not isinstance(before, dict) or not isinstance(after, dict) or before.get("username") != self.username
                or not re.fullmatch(r"[0-9a-f]{32}", str(before.get("operation")))
                or before["operation"] != after.get("operation")
                or not re.fullmatch(r"[a-z0-9]{7}", str(before.get("recipient")))
                or not isinstance(after.get("message_id"), str) or not re.fullmatch(MESSAGE_ID, after["message_id"])):
            raise IsdsStatusError("The ISDS receipt does not match the reserved operation.")
        try:
            delivery = self._delivery(after["message_id"])
            if (delivery.findtext("isds:dmDm/isds:dbIDRecipient", namespaces=NS) != before["recipient"]
                    or delivery.findtext("isds:dmDm/isds:dmSenderRefNumber", namespaces=NS) != before["operation"]):
                raise IsdsStatusError("The ISDS delivery metadata does not match the original dispatch.")
            return _delivery_status(delivery)
        except (OSError, HTTPException, ValueError, KeyError, OverflowError, ElementTree.ParseError):
            raise IsdsStatusError("Could not read delivery metadata for the ISDS pilot.") from None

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
