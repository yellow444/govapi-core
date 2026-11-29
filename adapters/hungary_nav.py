"""Read NAV Online Invoice v3 processing outcomes for an existing TEST transaction."""

from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
import hashlib
from http.client import HTTPSConnection, HTTPException
import re
import secrets
from xml.etree import ElementTree as ET


API = "http://schemas.nav.gov.hu/OSA/3.0/api"
COMMON = "http://schemas.nav.gov.hu/NTCA/1.0/common"
NS = {"a": API, "c": COMMON}
STATES = ("RECEIVED", "PROCESSING", "SAVED", "DONE", "ABORTED")
LIMIT = 2 * 1024 * 1024


class NavStatusError(Exception):
    """NAV TEST did not return a usable invoice processing status."""


class NavInvoiceTest:
    def __init__(self, login, password, taxpayer, signing_key, software_id, developer, contact):
        if (not re.fullmatch(r"[A-Za-z0-9]{6,15}", login) or not re.fullmatch(r"[0-9]{8}", taxpayer)
                or not re.fullmatch(r"[A-Z0-9-]{18}", software_id)
                or len(developer) > 512 or len(contact) > 200):
            raise ValueError("Invalid NAV TEST user or software configuration.")
        self.login, self.taxpayer, self.signing_key = login, taxpayer, signing_key
        self.password_hash = hashlib.sha512(password.encode()).hexdigest().upper()
        self.software = {"softwareId": software_id, "softwareName": "GovAPI Core",
                         "softwareOperation": "LOCAL_SOFTWARE", "softwareMainVersion": "1",
                         "softwareDevName": developer, "softwareDevContact": contact}

    def request(self, reference, request_id, now):
        timestamp = now.strftime("%Y%m%d%H%M%S")
        signature = hashlib.sha3_512((request_id + timestamp + self.signing_key).encode()).hexdigest().upper()
        root = ET.Element("QueryTransactionStatusRequest", {"xmlns": API, "xmlns:common": COMMON})
        header = ET.SubElement(root, "common:header")
        ET.SubElement(header, "common:requestId").text = request_id
        ET.SubElement(header, "common:timestamp").text = now.isoformat(timespec="milliseconds").replace("+00:00", "Z")
        ET.SubElement(header, "common:requestVersion").text = "3.0"
        ET.SubElement(header, "common:headerVersion").text = "1.0"
        user = ET.SubElement(root, "common:user")
        ET.SubElement(user, "common:login").text = self.login
        ET.SubElement(user, "common:passwordHash", cryptoType="SHA-512").text = self.password_hash
        ET.SubElement(user, "common:taxNumber").text = self.taxpayer
        ET.SubElement(user, "common:requestSignature", cryptoType="SHA3-512").text = signature
        software = ET.SubElement(root, "software")
        for name, value in self.software.items():
            ET.SubElement(software, name).text = value
        ET.SubElement(root, "transactionId").text = reference
        ET.SubElement(root, "returnOriginalRequest").text = "false"
        return ET.tostring(root, encoding="utf-8", xml_declaration=True)

    def status(self, reference):
        if not re.fullmatch(r"[+a-zA-Z0-9_]{1,30}", reference):
            raise ValueError("Use an existing NAV TEST transaction ID.")
        request_id = secrets.token_hex(15)
        body = self.request(reference, request_id, datetime.now(timezone.utc))
        try:
            with closing(HTTPSConnection("api-test.onlineszamla.nav.gov.hu", timeout=15)) as connection:
                connection.request("POST", "/invoiceService/v3/queryTransactionStatus", body,
                                   {"Content-Type": "application/xml", "Accept": "application/xml"})
                with connection.getresponse() as response:
                    if response.status != 200:
                        raise NavStatusError("NAV TEST did not accept this status lookup.")
                    raw = response.read(LIMIT + 1)
            if len(raw) > LIMIT:
                raise NavStatusError("NAV TEST response exceeded the size limit.")
            xml = raw.decode("utf-8-sig")
            if "<!DOCTYPE" in xml or "<!ENTITY" in xml or "\x00" in xml:
                raise NavStatusError("Unsupported NAV response.")
            root = ET.fromstring(xml)
        except (HTTPException, OSError, UnicodeError, ET.ParseError):
            raise NavStatusError("NAV TEST returned an unreadable response.") from None
        if (root.tag != f"{{{API}}}QueryTransactionStatusResponse"
                or root.findtext("c:header/c:requestId", namespaces=NS) != request_id
                or root.findtext("c:result/c:funcCode", namespaces=NS) != "OK"):
            raise NavStatusError("NAV TEST did not return the requested result.")
        counts = Counter(item.findtext("a:invoiceStatus", namespaces=NS) for item in
                         root.findall("a:processingResults/a:processingResult", NS))
        if any(state not in STATES for state in counts):
            raise NavStatusError("Unrecognized NAV invoice processing status.")
        summary = ", ".join(f"{state} ({counts[state]})" for state in STATES if counts[state])
        return {"state": summary or "No processing result", "events": []}
