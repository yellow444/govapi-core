"""Read an existing ordinary invoice in eSPap's FE-AP preproduction service."""

from base64 import b64encode
from datetime import date
import re
from urllib.parse import quote

from adapters.filing_soap import exchange, parse_xml
from adapters.submission_status import SubmissionStatusError, bearer_token


CBC = "{urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2}"
CAC = "{urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2}"
DOCUMENT_STATUS = "{urn:oasis:names:specification:ubl:schema:xsd:DocumentStatus-2}DocumentStatus"
STATES = {"ACCEPTED": "Accepted by technical validation", "ERROR": "Technical validation failed",
          "1": "Received by the buyer's FE-AP portal", "14": "Adjustment requested",
          "22": "Returned by buyer", "11": "Processed by buyer", "33": "Submitted for payment"}


def child(parent, tag):
    nodes = parent.findall(tag)
    if len(nodes) != 1:
        raise SubmissionStatusError("FE-AP returned incomplete or ambiguous document status.")
    return nodes[0]


def value(parent, name):
    node = child(parent, CBC + name)
    if len(node) or not node.text:
        raise SubmissionStatusError("FE-AP returned an unreadable status field.")
    return node.text


def vat(root, role):
    party = child(root, CAC + role)
    schemes = [s for s in party.findall(CAC + "PartyTaxScheme")
               if value(child(s, CAC + "TaxScheme"), "ID") == "VAT"]
    if len(schemes) != 1:
        raise SubmissionStatusError("FE-AP did not identify a single VAT party.")
    return value(schemes[0], "CompanyID")


class FeapPreproduction:
    def __init__(self, token, supplier_vat):
        self.token = bearer_token(token)
        if not re.fullmatch(r"PT[0-9]{9}", supplier_vat):
            raise ValueError("Use the Portuguese supplier VAT ID from the test invoice.")
        self.supplier = supplier_vat

    def status(self, reference):
        parts = reference.split("|", 2)
        if (len(parts) != 3 or not re.fullmatch(r"PT[0-9]{9}", parts[0])
                or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", parts[1])
                or not parts[2].isprintable() or not parts[2].strip() or parts[2] != parts[2].strip()):
            raise ValueError("Use the buyer VAT ID, invoice date and original invoice number.")
        buyer, issued, number = parts
        date.fromisoformat(issued)
        encoded = quote(b64encode(number.encode("utf-8")).decode("ascii"), safe="")
        path = (f"/Doc.WebApi.Services/api/DocumentPull/statusByBusinessKey/{buyer}/{self.supplier}/"
                f"{encoded}/INVOICE/{issued}")
        raw, _ = exchange(None, "ppr-svc.feap.gov.pt", 443, "GET", path,
                          {"Accept": "application/xml", "Authorization": f"Bearer {self.token}"})
        return {"state": STATES[self.document_status(raw, buyer, issued, number)], "events": []}

    def document_status(self, raw, buyer, issued, number):
        root = parse_xml(raw)
        if root.tag != DOCUMENT_STATUS or value(root, "CustomizationID") != "urn:feap.gov.pt:MSGSTS_CIUS-PT:1.2.0":
            raise SubmissionStatusError("Expected a CIUS-PT 1.2.0 status message.")
        result = child(root, CAC + "DocumentResponse")
        doc = child(result, CAC + "DocumentReference")
        if (value(doc, "ID") != number or value(doc, "IssueDate") != issued or value(doc, "DocumentTypeCode") != "380"
                or vat(root, "SenderParty") != buyer or vat(root, "ReceiverParty") != self.supplier):
            raise SubmissionStatusError("FE-AP returned the status of a different invoice.")
        code = value(child(result, CAC + "Response"), "ResponseCode")
        if code not in STATES:
            raise SubmissionStatusError("The status code is not supported for ordinary invoices.")
        return code
