"""Read an operator's existing asynchronous SUNAT electronic billing ticket in BETA."""

import base64
from contextlib import closing
from datetime import date
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
from io import BytesIO
import re
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile, ZIP_DEFLATED, ZIP_STORED
from zlib import error as CompressionError

from adapters.filing_soap import parse_xml
from adapters.submission_status import SubmissionStatusError


SOAP = "{http://schemas.xmlsoap.org/soap/envelope/}"
WSSE = "{http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-secext-1.0.xsd}"
SERVICE = "{http://service.sunat.gob.pe}"
HOST = "e-beta.sunat.gob.pe"
PATH = "/ol-ti-itcpfegem-beta/billService"
MAX_RESPONSE = 8 * 1024 * 1024
TICKET_STATES = {"0": "Processed successfully", "98": "Processing", "99": "Processed with errors"}
UBL = "urn:oasis:names:specification:ubl:schema:xsd:"
NS = {"a": UBL + "CommonAggregateComponents-2", "c": UBL + "CommonBasicComponents-2"}
SUMMARY = re.compile(r"RC-([0-9]{8})-[0-9]{1,5}")


def cdr_observation(value):
    match = re.fullmatch(r"(accepted|rejected)-([0-9]{4}-[0-9]{2}-[0-9]{2})", value)
    if not match or date.fromisoformat(match[2]).isoformat() != match[2]:
        raise ValueError("Invalid daily summary receipt observation.")
    return {"status": "Daily summary " + match[1], "cdr_date": match[2]}


def field(root, path):
    elements = root.findall(path, NS)
    if len(elements) != 1 or len(elements[0]) or not elements[0].text:
        raise ValueError("Missing or ambiguous CDR field.")
    return elements[0].text.strip()


def read_cdr(status, issuer, summary):
    """Read one daily summary receipt delivered by the authenticated ticket query."""
    encoded = field(status, "content")
    data = base64.b64decode(b"".join(encoded.encode("ascii").split()), validate=True)
    stem = f"{issuer}-{summary}"
    with ZipFile(BytesIO(data)) as archive:
        files = archive.infolist()
        if (len(files) != 1 or files[0].filename.lower() != f"r-{stem}.xml".lower()
                or files[0].flag_bits & 1 or files[0].compress_type not in (ZIP_STORED, ZIP_DEFLATED)
                or not 0 < files[0].file_size <= 1024 * 1024):
            raise ValueError("Expected the selected summary's CDR XML.")
        raw = archive.read(files[0])
        latin1 = re.match(br"""^<\?xml\s+[^?]*encoding\s*=\s*["']ISO-8859-1["']""", raw[:180], re.I)
        root = parse_xml(raw.decode("iso-8859-1") if latin1 else raw)
    if (root.tag != "{" + UBL + "ApplicationResponse-2}ApplicationResponse"
            or len(root.findall("a:ReceiverParty", NS)) != 1
            or field(root, "a:ReceiverParty/a:PartyIdentification/c:ID") != issuer):
        raise ValueError("The CDR receiver must be the summary issuer.")
    documents = root.findall("a:DocumentResponse", NS)
    if len(documents) != 1:
        raise ValueError("Expected one summary response.")
    document = documents[0]
    identities = {summary, stem, stem + ".xml", stem + ".XML"}
    if (len(document.findall("a:Response", NS)) != 1 or len(document.findall("a:DocumentReference", NS)) != 1
            or field(document, "a:Response/c:ReferenceID") not in identities
            or field(document, "a:DocumentReference/c:ID") not in identities):
        raise ValueError("The CDR identifies a different summary.")
    outcome = field(document, "a:Response/c:ResponseCode")
    day = field(root, "c:ResponseDate")
    if not re.fullmatch(r"0|[1-9][0-9]{0,3}", outcome) or date.fromisoformat(day).isoformat() != day:
        raise ValueError("Invalid CDR outcome or generation date.")
    return {"cdr_state": "Accepted" if outcome == "0" else "Rejected", "cdr_date": day}


class SunatBeta:
    def __init__(self, username, password):
        self.username = username
        self.password = password

    def receipt_selector(self, reference):
        prefix, sep, value = reference.partition("|")
        if not sep or not prefix.startswith("cdr:"):
            return None
        summary = prefix[4:]
        match = SUMMARY.fullmatch(summary)
        if (not match or not re.fullmatch(r"[0-9]{11}.+", self.username) or not value.isprintable()
                or not 1 <= len(value) <= 120):
            raise ValueError("Configure the BETA ticket, issuer and original RC summary.")
        day = match[1]
        date(int(day[:4]), int(day[4:6]), int(day[6:]))
        return self.username[:11], summary, value

    def binding(self, reference):
        selected = self.receipt_selector(reference)
        if not selected:
            raise ValueError("Select an original summary as well as its processing ticket.")
        return sha256("|".join(("pe", "beta", *selected)).encode()).hexdigest()

    def status(self, reference):
        selected = self.receipt_selector(reference)
        ticket = selected[2] if selected else reference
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
            result = {"state": TICKET_STATES[codes[0].text], "events": []}
            if selected:
                result.update(environment="test", cdr_state="Pending" if codes[0].text == "98" else "Unconfirmed")
                if codes[0].text != "98":
                    try:
                        result.update(read_cdr(statuses[0], *selected[:2]))
                    except (BadZipFile, CompressionError, OSError, ValueError, RuntimeError, SubmissionStatusError):
                        pass  # The batch status is still available if its receipt cannot be matched.
            return result
        except (HTTPException, OSError, UnicodeError, ET.ParseError):
            raise SubmissionStatusError("SUNAT BETA returned no readable result.") from None
