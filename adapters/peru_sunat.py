"""Read an operator's existing asynchronous SUNAT electronic billing ticket in BETA."""

from contextlib import closing
from http.client import HTTPException, HTTPSConnection
from xml.etree import ElementTree as ET

from adapters.submission_status import SubmissionStatusError


SOAP = "{http://schemas.xmlsoap.org/soap/envelope/}"
WSSE = "{http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-secext-1.0.xsd}"
SERVICE = "{http://service.sunat.gob.pe}"
HOST = "e-beta.sunat.gob.pe"
PATH = "/ol-ti-itcpfegem-beta/billService"
MAX_RESPONSE = 8 * 1024 * 1024
TICKET_STATES = {"0": "Processed successfully", "98": "Processing", "99": "Processed with errors"}


class SunatBeta:
    def __init__(self, username, password):
        self.username = username
        self.password = password

    def status(self, ticket):
        if not ticket or len(ticket) > 120 or not ticket.isprintable():
            raise ValueError("Use the original BETA ticket from the operator's submission.")
        envelope = ET.Element(SOAP + "Envelope")
        header = ET.SubElement(envelope, SOAP + "Header")
        token = ET.SubElement(ET.SubElement(header, WSSE + "Security"), WSSE + "UsernameToken")
        ET.SubElement(token, WSSE + "Username").text = self.username
        ET.SubElement(token, WSSE + "Password").text = self.password
        query = ET.SubElement(ET.SubElement(envelope, SOAP + "Body"), SERVICE + "getStatus")
        ET.SubElement(query, "ticket").text = ticket
        headers = {"Content-Type": "text/xml; charset=utf-8", "SOAPAction": '"urn:getStatus"'}
        try:
            with closing(HTTPSConnection(HOST, timeout=15)) as connection:
                connection.request("POST", PATH, ET.tostring(envelope, encoding="utf-8"), headers)
                with connection.getresponse() as response:
                    if response.status != 200:
                        raise SubmissionStatusError("SUNAT BETA could not read the ticket.")
                    raw = response.read(MAX_RESPONSE + 1)
            if len(raw) > MAX_RESPONSE:
                raise SubmissionStatusError("The BETA receipt exceeds the size limit.")
            xml = raw.decode("utf-8-sig")
            if "<!DOCTYPE" in xml or "<!ENTITY" in xml or "\x00" in xml:
                raise SubmissionStatusError("Unsupported SOAP response.")
            envelope = ET.fromstring(xml)
            bodies = envelope.findall(SOAP + "Body")
            if envelope.tag != SOAP + "Envelope" or len(bodies) != 1 or len(bodies[0]) != 1:
                raise SubmissionStatusError("Expected one SOAP result.")
            result = bodies[0][0]
            statuses = result.findall("status")
            if result.tag != SERVICE + "getStatusResponse" or len(statuses) != 1:
                raise SubmissionStatusError("SUNAT returned no unique ticket result.")
            codes = statuses[0].findall("statusCode")
            if len(codes) != 1 or codes[0].text not in TICKET_STATES:
                raise SubmissionStatusError("Unknown SUNAT processing outcome.")
            return {"state": TICKET_STATES[codes[0].text], "events": []}
        except (HTTPException, OSError, UnicodeError, ET.ParseError):
            raise SubmissionStatusError("SUNAT BETA returned no readable result.") from None
