"""Read the document-level state of a known Georgian Revenue Service waybill."""

from contextlib import closing
from http.client import HTTPException, HTTPSConnection
import re
from xml.etree import ElementTree as ET


SOAP = "http://schemas.xmlsoap.org/soap/envelope/"
SERVICE = "http://tempuri.org/"
HOST = "services.rs.ge"
PATH = "/WayBillService/WayBillService.asmx"
LIMIT = 4 * 1024 * 1024
STATES = {"0": "Saved", "1": "Activated", "2": "Closed", "-2": "Provider code -2"}


class WaybillStatusError(Exception):
    """The service returned no usable status for the configured waybill."""


class GeorgiaWaybill:
    def __init__(self, username, password):
        if not username or not password or re.search(r"[\x00-\x1f\x7f]", username + password):
            raise ValueError("Configure a Revenue Service waybill service user.")
        self.username = username
        self.password = password

    def status(self, reference):
        if not re.fullmatch(r"[1-9][0-9]{0,9}", reference) or int(reference) > 2147483647:
            raise ValueError("Use the numeric ID of an existing waybill.")
        envelope = ET.Element(f"{{{SOAP}}}Envelope")
        body = ET.SubElement(envelope, f"{{{SOAP}}}Body")
        operation = ET.SubElement(body, "get_waybill", xmlns=SERVICE)
        for field, value in (("su", self.username), ("sp", self.password), ("waybill_id", reference)):
            ET.SubElement(operation, field).text = value
        headers = {"Content-Type": "text/xml; charset=utf-8", "SOAPAction": f'"{SERVICE}get_waybill"'}
        try:
            with closing(HTTPSConnection(HOST, timeout=15)) as connection:
                connection.request("POST", PATH, ET.tostring(envelope, encoding="utf-8"), headers)
                with connection.getresponse() as response:
                    if response.status != 200:
                        raise WaybillStatusError("The Revenue Service could not provide the waybill.")
                    raw = response.read(LIMIT + 1)
            if len(raw) > LIMIT:
                raise WaybillStatusError("The waybill response exceeded the read limit.")
            xml = raw.decode("utf-8-sig")
            if "<!DOCTYPE" in xml or "<!ENTITY" in xml or "\x00" in xml:
                raise WaybillStatusError("Unsupported waybill response.")
            root = ET.fromstring(xml)
        except (OSError, HTTPException, UnicodeError, ET.ParseError):
            raise WaybillStatusError("Could not read the waybill response.") from None
        path = f"{{{SOAP}}}Body/{{{SERVICE}}}get_waybillResponse/{{{SERVICE}}}get_waybillResult"
        results = root.findall(path)
        if (root.tag != f"{{{SOAP}}}Envelope" or root.find(f"{{{SOAP}}}Body/{{{SOAP}}}Fault") is not None
                or len(results) != 1 or len(results[0]) != 1):
            raise WaybillStatusError("Missing waybill result.")
        waybill = results[0][0]
        if waybill.tag not in ("WAYBILL", f"{{{SERVICE}}}WAYBILL"):
            raise WaybillStatusError("Expected a waybill.")
        prefix = waybill.tag.removesuffix("WAYBILL")
        identifiers = waybill.findall(prefix + "ID")
        states = waybill.findall(prefix + "STATUS")
        if len(identifiers) != 1 or identifiers[0].text != reference or len(states) != 1:
            raise WaybillStatusError("The service did not return the configured waybill.")
        state = STATES.get(states[0].text)
        if state is None:
            raise WaybillStatusError("Unrecognized waybill state.")
        return {"state": state, "events": []}
