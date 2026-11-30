"""Correlate a saved ZATCA Integration Sandbox clearance exchange to one invoice."""

import base64
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from adapters.submission_status import SubmissionStatusError


ENDPOINT = "https://gw-fatoora.zatca.gov.sa/e-invoicing/developer-portal/invoices/clearance/single"
SOURCE = "Operator-saved ZATCA Integration Sandbox clearance response"
LIMIT = 4 * 1024 * 1024
UUID = r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}"
REFERENCE = re.compile(rf"(3[0-9]{{13}}3)\|({UUID})\|([A-Za-z0-9+/]{{43}}=)")
UBL = "urn:oasis:names:specification:ubl:schema:xsd:"
NS = {p: UBL + kind + "-2" for p, kind in (
    ("ext", "CommonExtensionComponents"), ("cbc", "CommonBasicComponents"), ("cac", "CommonAggregateComponents"),
    ("sig", "CommonSignatureComponents"), ("sac", "SignatureAggregateComponents"))}
NS["ds"] = "http://www.w3.org/2000/09/xmldsig#"
DIGEST_REF = ("ext:UBLExtensions/ext:UBLExtension/ext:ExtensionContent/sig:UBLDocumentSignatures/"
              "sac:SignatureInformation/ds:Signature/ds:SignedInfo/ds:Reference[@Id='invoiceSignedData']")
XADES = "urn:oasis:names:specification:ubl:dsig:enveloped:xades"


def unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError
    return fields


def one(node, path):
    (child,) = node.findall(path, NS)
    return child


def read_invoice(encoded, vat, uuid):
    xml = base64.b64decode(encoded, validate=True).decode("utf-8-sig")
    if "\0" in xml or "<!DOCTYPE" in xml.upper() or "<!ENTITY" in xml.upper():
        raise ValueError
    root = ET.fromstring(xml)
    if root.tag != "{" + UBL + "Invoice-2}Invoice" or one(root, "cbc:UUID").text != uuid:
        raise ValueError
    supplier = one(root, "cac:AccountingSupplierParty/cac:Party/cac:PartyTaxScheme")
    if one(supplier, "cac:TaxScheme/cbc:ID").text != "VAT" or one(supplier, "cbc:CompanyID").text != vat:
        raise ValueError
    kind = one(root, "cbc:InvoiceTypeCode")
    if (kind.text != "388" or not re.fullmatch(r"01[01]{5}", kind.get("name", ""))
            or not (one(root, "cbc:ID").text or "").strip() or not root.findall("cac:InvoiceLine", NS)):
        raise ValueError
    return root


def business_content(invoice):
    # ZATCA adds a signature and QR. Compare all remaining business elements, order and attributes.
    for extensions in invoice.findall("ext:UBLExtensions", NS):
        extension = one(extensions, "ext:UBLExtension")
        if len(extensions) != 1 or one(extension, "ext:ExtensionURI").text != XADES:
            raise ValueError
        one(extension, "ext:ExtensionContent/sig:UBLDocumentSignatures")
    for signature in invoice.findall("cac:Signature", NS):
        if one(signature, "cbc:SignatureMethod").text != XADES:
            raise ValueError
    for path in ("ext:UBLExtensions", "cac:Signature", "cac:AdditionalDocumentReference[cbc:ID='QR']"):
        nodes = invoice.findall(path, NS)
        if len(nodes) > 1:
            raise ValueError
        if nodes:
            invoice.remove(nodes[0])
    return [(node.tag, len(node), node.attrib,
             None if len(node) and not (node.text or "").strip() else node.text,
             node.tail if (node.tail or "").strip() else None) for node in invoice.iter()]


def matched_clearance(exchange, vat, uuid, expected_hash):
    if not isinstance(exchange, dict) or set(exchange) != {"endpoint", "method", "http_status", "request", "response"}:
        raise ValueError
    if (exchange["endpoint"] != ENDPOINT or exchange["method"] != "POST"
            or base64.b64encode(base64.b64decode(expected_hash, validate=True)).decode() != expected_hash):
        raise ValueError
    code = exchange["http_status"]
    if type(code) is not int or code not in (200, 202):
        raise ValueError
    request, response = exchange["request"], exchange["response"]
    if request["uuid"] != uuid or request["invoiceHash"] != expected_hash or response["clearanceStatus"] != "CLEARED":
        raise ValueError
    validation = response["validationResults"]
    warnings = validation["warningMessages"]
    if (validation["errorMessages"] != [] or not isinstance(warnings, list)
            or (code, validation["status"], bool(warnings)) not in ((200, "PASS", False), (202, "WARNING", True))):
        raise ValueError
    original = read_invoice(request["invoice"], vat, uuid)
    returned = read_invoice(response["clearedInvoice"], vat, uuid)
    digest = one(returned, DIGEST_REF)
    if (digest.get("URI") != "" or one(digest, "ds:DigestMethod").get("Algorithm") != "http://www.w3.org/2001/04/xmlenc#sha256"
            or one(digest, "ds:DigestValue").text != expected_hash or business_content(original) != business_content(returned)):
        raise ValueError
    state = "Saved clearance matched with warnings" if warnings else "Saved clearance matched"
    return {"state": state, "environment": "test", "source": SOURCE, "events": []}


class SaudiClearance:
    def __init__(self, directory):
        self.root = Path(directory).expanduser().resolve()
        if not self.root.is_dir() or self.root.is_relative_to(Path(__file__).resolve().parents[1]):
            raise ValueError("Set GOVAPI_SA_CLEARANCE_DIR to a private directory outside the Core checkout.")

    def status(self, reference):
        match = REFERENCE.fullmatch(reference)
        if not match:
            raise ValueError("Configure the seller VAT, invoice UUID and request hash from the original invoice log.")
        vat, uuid, expected_hash = match.groups()
        path = (self.root / (uuid + ".json")).resolve()
        if path.parent != self.root:
            raise ValueError("Keep the saved exchange in the configured directory.")
        try:
            with path.open("rb") as stream:
                raw = stream.read(LIMIT + 1)
            if len(raw) > LIMIT:
                raise ValueError
            exchange = json.loads(raw, object_pairs_hook=unique_fields)
            return matched_clearance(exchange, vat, uuid, expected_hash)
        except (OSError, ET.ParseError, LookupError, RecursionError, TypeError, ValueError):
            raise SubmissionStatusError("No matching saved Saudi sandbox clearance exchange was available.") from None
