"""Read one organization's Mina meddelanden Message/v3 distribution in TEST."""

import re
from xml.etree import ElementTree as ET

from adapters.filing_soap import client_context, exchange, parse_xml
from adapters.submission_status import SubmissionStatusError


HOST = "notarealhost.skatteverket.se"
PATH = "/webservice/mmacc/Message/v3"
SOAP = "{http://schemas.xmlsoap.org/soap/envelope/}"
MESSAGE = "{http://minameddelanden.gov.se/schema/Message}"
V3 = "{http://minameddelanden.gov.se/schema/Message/v3}"
ORG = re.compile(r"16[0-9]{10}")
STATES = {"Pending": "Distribution pending", "Delivered": "Delivered to mailbox operator",
          "DeliveryFailed": "Digital delivery failed"}


def distribution_ref(reference):
    distribution, separator, recipient = reference.rpartition("|")
    if (not separator or not ORG.fullmatch(recipient) or not 1 <= len(distribution) <= 50
            or not distribution.isprintable() or not distribution.strip()):
        raise ValueError("Configure one distribution ID and one recipient organization.")
    return distribution, recipient


def read_status(raw, recipient):
    root = parse_xml(raw)
    bodies = root.findall(SOAP + "Body")
    if root.tag != SOAP + "Envelope" or len(bodies) != 1 or len(bodies[0]) != 1:
        raise SubmissionStatusError("Expected one SOAP message.")
    response = bodies[0][0]
    if (response.tag != V3 + "checkDistributionStatusResponse" or len(response) != 1
            or response[0].tag != V3 + "return"):
        raise SubmissionStatusError("Expected the result for a single-recipient distribution.")
    fields = list(response[0])
    if ([node.tag for node in fields] != [MESSAGE + name for name in ("RecipientId", "Type", "DeliveryStatus")]
            or any(len(node) for node in fields) or fields[0].text != recipient or fields[1].text != "Digital"
            or fields[2].text not in STATES):
        raise SubmissionStatusError("No recognized digital result for the configured recipient organization.")
    return {"state": STATES[fields[2].text], "events": []}


class MinaMessageStatus:
    def __init__(self, sender, certificate, key, password, references):
        if not ORG.fullmatch(sender):
            raise ValueError("Use the enrolled sender's organization identifier.")
        for alias, ref in references.items():
            distribution, recipient = distribution_ref(ref)
            if alias in (sender, recipient, distribution.lower()):
                raise ValueError("Choose an alias independent of the digital mail identifiers.")
        self.sender = sender
        self.context = client_context(certificate, key, password)

    def status(self, reference):
        distribution, recipient = distribution_ref(reference)
        envelope = ET.Element(SOAP + "Envelope")
        request = ET.SubElement(ET.SubElement(envelope, SOAP + "Body"), V3 + "checkDistributionStatus")
        ET.SubElement(request, V3 + "senderId").text = self.sender
        ET.SubElement(request, V3 + "distributionId").text = distribution
        raw, _ = exchange(self.context, HOST, 443, "POST", PATH,
                          {"Content-Type": "text/xml; charset=utf-8", "SOAPAction": '""'},
                          ET.tostring(envelope, encoding="utf-8", xml_declaration=True))
        return read_status(raw, recipient)
