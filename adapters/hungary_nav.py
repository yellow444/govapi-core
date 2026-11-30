"""Read processing of one operator-selected NAV TEST invoice, or summarize a transaction."""

import base64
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
DATA = "http://schemas.nav.gov.hu/OSA/3.0/data"
BASE = "http://schemas.nav.gov.hu/OSA/3.0/base"
NS = {"a": API, "c": COMMON, "d": DATA, "b": BASE}
STATES = ("RECEIVED", "PROCESSING", "SAVED", "DONE", "ABORTED")
SOURCE = "NAV Online Invoice TEST · selected invoice report"
TX = re.compile(r"[+A-Za-z0-9_]{1,30}")
LIMIT = 2 * 1024 * 1024
INVOICE_LIMIT = 512 * 1024


class NavStatusError(Exception):
    """NAV TEST did not return a usable result."""


def one(node, path):
    values = node.findall(path, NS)
    if len(values) != 1:
        raise NavStatusError("NAV returned a missing or ambiguous field.")
    return values[0]


def scalar(node, path):
    child = one(node, path)
    if len(child) or not child.text:
        raise NavStatusError("NAV returned an unusable value.")
    return child.text


def xml(raw, limit):
    try:
        if not 0 < len(raw) <= limit:
            raise ValueError
        text = raw.decode("utf-8-sig")
        if "<!DOCTYPE" in text or "<!ENTITY" in text or "\0" in text:
            raise ValueError
        return ET.fromstring(text)
    except (ValueError, ET.ParseError):
        raise NavStatusError("Invalid or oversized NAV XML.") from None


def binary_value(node, path):
    encoded = re.sub(r"[ \t\r\n]", "", scalar(node, path))
    try:
        return base64.b64decode(encoded, validate=True)
    except ValueError:
        raise NavStatusError("NAV returned an invalid Base64 field.") from None


def selection(reference):
    parts = reference.split("|")
    if not TX.fullmatch(parts[0]):
        raise ValueError("Use an existing NAV TEST transaction ID.")
    if len(parts) == 1:
        return parts[0], None, None
    if (len(parts) != 3 or not re.fullmatch(r"(?:[1-9][0-9]?|100)", parts[1])
            or not re.fullmatch(r"[a-f0-9]{64}", parts[2])):
        raise ValueError("Use a transaction ID, item index and original invoice SHA-256.")
    return tuple(parts)


def invoice_identity(raw, taxpayer, recipient=None):
    root = xml(raw, INVOICE_LIMIT)
    if root.tag != f"{{{DATA}}}InvoiceData":
        raise NavStatusError("Expected a NAV v3 invoice data document.")
    main = one(root, "d:invoiceMain")
    invoice = one(main, "d:invoice")
    if (len(main) != 1 or invoice.find("d:invoiceReference", NS) is not None
            or scalar(root, "d:completenessIndicator") not in ("false", "0")):
        raise NavStatusError("Use an ordinary, original invoice report.")
    head = one(invoice, "d:invoiceHead")
    supplier = one(head, "d:supplierInfo")
    if scalar(supplier, "d:supplierTaxNumber/b:taxpayerId") != taxpayer:
        raise NavStatusError("The original invoice does not match the configured issuer.")
    number = scalar(root, "d:invoiceNumber")
    if len(number) > 50:
        raise NavStatusError("Invalid original invoice number.")
    if recipient is not None:
        customer = one(head, "d:customerInfo")
        if (scalar(customer, "d:customerVatStatus") != "DOMESTIC"
                or scalar(customer, "d:customerVatData/d:customerTaxNumber/b:taxpayerId") != recipient
                or scalar(head, "d:invoiceDetail/d:invoiceCategory") != "NORMAL"):
            raise NavStatusError("Prepare one normal invoice for the selected domestic TEST buyer.")
        if not re.fullmatch(r"GOVAPI-TEST-[A-Z0-9-]{1,38}", number):
            raise NavStatusError("Use a new GOVAPI-TEST- invoice number for the synthetic report.")
        if not one(invoice, "d:invoiceLines").findall("d:line", NS):
            raise NavStatusError("The synthetic invoice needs at least one line.")
        one(invoice, "d:invoiceSummary")
    return number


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

    def envelope(self, operation, request_id, now, index_hash=""):
        timestamp = now.strftime("%Y%m%d%H%M%S")
        signature = hashlib.sha3_512((request_id + timestamp + self.signing_key + index_hash).encode()).hexdigest().upper()
        root = ET.Element(operation[0].upper() + operation[1:] + "Request", {"xmlns": API, "xmlns:common": COMMON})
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
        return root

    def request(self, reference, request_id, now, original=False):
        root = self.envelope("queryTransactionStatus", request_id, now)
        ET.SubElement(root, "transactionId").text = reference
        ET.SubElement(root, "returnOriginalRequest").text = "true" if original else "false"
        return ET.tostring(root, encoding="utf-8", xml_declaration=True)

    def exchange(self, operation, body, request_id):
        try:
            with closing(HTTPSConnection("api-test.onlineszamla.nav.gov.hu", timeout=12)) as connection:
                connection.request("POST", "/invoiceService/v3/" + operation, body,
                                   {"Content-Type": "application/xml", "Accept": "application/xml"})
                with connection.getresponse() as response:
                    if response.status != 200:
                        raise NavStatusError("NAV TEST did not accept this operation.")
                    raw = response.read(LIMIT + 1)
        except (HTTPException, OSError):
            raise NavStatusError("NAV TEST did not return a response.") from None
        root = xml(raw, LIMIT)
        name = operation[0].upper() + operation[1:] + "Response"
        if (root.tag != f"{{{API}}}{name}" or scalar(root, "c:header/c:requestId") != request_id
                or scalar(root, "c:result/c:funcCode") != "OK"):
            raise NavStatusError("NAV TEST did not confirm the requested operation.")
        return root

    def status(self, reference):
        transaction, index, digest = selection(reference)
        request_id = secrets.token_hex(15)
        body = self.request(transaction, request_id, datetime.now(timezone.utc), original=index is not None)
        root = self.exchange("queryTransactionStatus", body, request_id)
        rows = root.findall("a:processingResults/a:processingResult", NS)
        if index is None:
            counts = Counter(scalar(item, "a:invoiceStatus") for item in rows)
            if any(state not in STATES for state in counts):
                raise NavStatusError("Unrecognized NAV invoice processing status.")
            summary = ", ".join(f"{state} ({counts[state]})" for state in STATES if counts[state])
            return {"state": summary or "No processing result", "events": []}
        results = one(root, "a:processingResults")
        if scalar(results, "a:originalRequestVersion") != "3.0" or results.find("a:annulmentData", NS) is not None:
            raise NavStatusError("A NAV v3 invoice report is required.")
        matches = [row for row in rows if scalar(row, "a:index") == index]
        if len(matches) != 1 or matches[0].find("a:batchIndex", NS) is not None:
            raise NavStatusError("Expected one ordinary reporting item at the requested index.")
        item = matches[0]
        state = scalar(item, "a:invoiceStatus")
        if state not in STATES or scalar(item, "a:compressedContentIndicator") not in ("false", "0"):
            raise NavStatusError("The reporting item is unsupported.")
        raw = binary_value(item, "a:originalRequest")
        if hashlib.sha256(raw).hexdigest() != digest:
            raise NavStatusError("The original invoice did not match the selected report.")
        invoice_identity(raw, self.taxpayer)
        return {"state": state, "source": SOURCE, "environment": "test", "events": []}

    def reference_binding(self, reference):
        transaction, index, digest = selection(reference)
        if not index:
            raise ValueError("Choose one invoice item for Bell.")
        return hashlib.sha256(f"hu|test|{self.taxpayer}|{transaction}|{index}|{digest}".encode()).hexdigest()
