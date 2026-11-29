"""Read metadata for an existing incoming FURS reply to a single beta request."""

from datetime import datetime, timezone
import re
from xml.etree import ElementTree as ET

from adapters.filing_soap import client_context, exchange, parse_xml
from adapters.submission_status import SubmissionStatusError


SOAP = "{http://schemas.xmlsoap.org/soap/envelope/}"
NAMESPACE = "http://beta.edavki.durs.si/WebServices/SoapPortal-1"
API = "{" + NAMESPACE + "}"
DOC = "{http://edavki.durs.si/WebServices/SoapPortal/Schemas/DocumentInfo_1.xsd}"
OPERATION = "GetReceivedDocumentListByReferenceEdpNumber"
REPLY_DEPOSITED = "Reply deposited"
EDP_NUMBER = r"EDP-[0-9]{8}-[0-9]{1,18}"
STATES = {
    "10": "Under construction", "20": "Prepared", "30": "Deposited", "31": "Reminder sent",
    "32": "Served", "33": "Deemed served", "34": "Pending service", "37": "Awaiting review",
    "38": "Approved", "39": "Reclassified", "40": "In process", "42": "Decision issued",
    "45": "In process under review", "50": "Processed successfully", "60": "Processed with an error",
    "62": "Wrong filing channel", "65": "Withdrawn", "70": "Revoked", "75": "Replaced",
    "80": "Rejected", "85": "Informational",
}


def field(node, name):
    matches = node.findall(name)
    if len(matches) != 1 or len(matches[0]) or not matches[0].text:
        raise SubmissionStatusError("Missing or ambiguous eDavki document metadata.")
    return matches[0].text


class EdavkiBetaReply:
    def __init__(self, handle, certificate, key, password=None):
        if not 1 <= len(handle) <= 2048 or not handle.isprintable():
            raise ValueError("Use a current eDavki beta SOAP session handle.")
        self.handle = handle
        self.context = client_context(certificate, key, password)

    def status(self, reference):
        match = re.fullmatch(f"({EDP_NUMBER})/({EDP_NUMBER})/([A-Za-z][A-Za-z0-9_-]{{0,39}})", reference)
        if not match or match[1] == match[2]:
            raise ValueError("Use the request number, reply number and reply form code.")
        request_id, reply_id, form = match.groups()
        envelope = ET.Element(SOAP + "Envelope")
        operation = ET.SubElement(ET.SubElement(envelope, SOAP + "Body"), API + OPERATION)
        for key, value in (("handle", self.handle), ("refEdpNumber", request_id), ("typeFormEnum", form)):
            ET.SubElement(operation, API + key).text = value
        headers = {"Content-Type": "text/xml; charset=utf-8", "SOAPAction": f'"{NAMESPACE}/{OPERATION}"'}
        raw, _ = exchange(self.context, "beta.edavki.durs.si", 443, "POST", "/SoapPortal/EdpSoapService.asmx",
                          headers, ET.tostring(envelope, encoding="utf-8", xml_declaration=True))
        root = parse_xml(raw)
        bodies = root.findall(SOAP + "Body")
        if (root.tag != SOAP + "Envelope" or len(bodies) != 1 or len(bodies[0]) != 1
                or bodies[0][0].tag != API + OPERATION + "Response"):
            raise SubmissionStatusError("Expected the eDavki reply metadata response.")
        rows = parse_xml(field(bodies[0][0], API + OPERATION + "Result"))
        if rows.tag != DOC + "DocumentList" or any(row.tag != DOC + "DocumentInfo" for row in rows):
            raise SubmissionStatusError("Expected an eDavki document list.")
        found = [row for row in rows if field(row, DOC + "documentNumber") == reply_id]
        if len(found) != 1:
            raise SubmissionStatusError("The expected reply is unavailable or ambiguous.")
        row = found[0]
        forms = row.findall(DOC + "form")
        if (len(forms) != 1 or field(forms[0], DOC + "type") != form
                or field(row, DOC + "requestDocumentNumber") != request_id):
            raise SubmissionStatusError("The reply does not match the original request and form.")
        code = field(row, DOC + "status")
        if code not in STATES:
            raise SubmissionStatusError("Unknown FURS document status.")
        try:
            timestamp = datetime.fromisoformat(field(row, DOC + "depositedTimestamp"))
            events = []
            if timestamp.utcoffset() is not None:
                events.append({"type": REPLY_DEPOSITED, "timestamp": timestamp.astimezone(timezone.utc).isoformat()})
        except (ValueError, OverflowError):
            raise SubmissionStatusError("Invalid FURS reply deposit timestamp.") from None
        return {"state": STATES[code], "events": events}
