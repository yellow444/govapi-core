import base64
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

from adapters.saudi_clearance import ENDPOINT, NS, SOURCE, SaudiClearance, UBL, XADES
from adapters.submission_status import SubmissionStatusError


UUID = "-".join("a" * size for size in (8, 4, 4, 4, 12))
VAT = "3" + "0" * 13 + "3"
HASH = base64.b64encode(hashlib.sha256(b"synthetic digest").digest()).decode()


def element(parent, path, text=None, **attrs):
    for part in path.split("/"):
        ns, tag = part.split(":")
        parent = ET.SubElement(parent, "{" + NS[ns] + "}" + tag)
    parent.text = text
    parent.attrib.update(attrs)
    return parent


def encoded(invoice):
    return base64.b64encode(ET.tostring(invoice)).decode()


def synthetic_exchange():
    original = ET.Element("{" + UBL + "Invoice-2}Invoice")
    element(original, "cbc:UUID", UUID)
    element(original, "cbc:ID", "fixture-invoice")
    element(original, "cbc:InvoiceTypeCode", "388", name="0100000")
    supplier = element(original, "cac:AccountingSupplierParty/cac:Party/cac:PartyTaxScheme")
    element(supplier, "cbc:CompanyID", VAT)
    element(supplier, "cac:TaxScheme/cbc:ID", "VAT")
    element(original, "cac:InvoiceLine/cbc:ID", "synthetic-line")
    stamped = deepcopy(original)
    extension = element(stamped, "ext:UBLExtensions/ext:UBLExtension")
    element(extension, "ext:ExtensionURI", XADES)
    ref = element(extension, "ext:ExtensionContent/sig:UBLDocumentSignatures/"
                           "sac:SignatureInformation/ds:Signature/ds:SignedInfo/ds:Reference",
                  Id="invoiceSignedData", URI="")
    element(ref, "ds:DigestMethod", Algorithm="http://www.w3.org/2001/04/xmlenc#sha256")
    element(ref, "ds:DigestValue", HASH)
    return {"method": "POST", "endpoint": ENDPOINT, "http_status": 200,
            "request": {"uuid": UUID, "invoiceHash": HASH, "invoice": encoded(original)},
            "response": {"clearanceStatus": "CLEARED", "clearedInvoice": encoded(stamped),
                         "validationResults": {"status": "PASS", "errorMessages": [], "warningMessages": []}}}


class SaudiClearanceTests(unittest.TestCase):
    def setUp(self):
        local = tempfile.TemporaryDirectory()
        self.addCleanup(local.cleanup)
        self.reader = SaudiClearance(local.name)
        self.path = Path(local.name) / (UUID + ".json")
        self.ref = "|".join([VAT, UUID, HASH])

    def read(self, data):
        self.path.write_text(json.dumps(data), encoding="utf-8")
        return self.reader.status(self.ref)

    def test_private_approved_fields_and_warnings(self):
        saved = synthetic_exchange()
        self.assertEqual(self.read(saved), {"state": "Saved clearance matched", "environment": "test",
                                            "source": SOURCE, "events": []})
        saved["http_status"] = 202
        saved["response"]["validationResults"].update(status="WARNING", warningMessages=[{"message": "private"}])
        self.assertEqual(self.read(saved)["state"], "Saved clearance matched with warnings")

    def test_context_and_independent_identity(self):
        for change in ({"endpoint": ENDPOINT.replace("developer-portal", "simulation")}, {"http_status": 208},
                       {"http_status": 400}, {"http_status": 202}, {"method": "GET"},
                       {"response": {"reportingStatus": "REPORTED"}}, {"headers": {"private": "fixture"}}):
            with self.subTest(change=change), self.assertRaises(SubmissionStatusError):
                self.read(dict(synthetic_exchange(), **change))
        saved = synthetic_exchange()
        self.read(saved)
        with self.assertRaises(SubmissionStatusError):
            self.reader.status(self.ref.replace(VAT, "3" + "1" * 13 + "3"))
        with self.assertRaises(SubmissionStatusError):
            self.reader.status(self.ref.replace(HASH, base64.b64encode(b"x" * 32).decode()))

    def test_reused_identifiers_cannot_cross_match_invoices(self):
        for field, value in ((".//cac:InvoiceLine/cbc:ID", "different line"), ("cbc:UUID", "different"),
                             (".//ds:DigestValue", base64.b64encode(b"x" * 32).decode()),
                             ("cac:AccountingSupplierParty/cac:Party/cac:PartyTaxScheme/cbc:CompanyID", "different")):
            saved = synthetic_exchange()
            root = ET.fromstring(base64.b64decode(saved["response"]["clearedInvoice"]))
            root.find(field, NS).text = value
            saved["response"]["clearedInvoice"] = encoded(root)
            with self.subTest(field=field), self.assertRaises(SubmissionStatusError):
                self.read(saved)

    def test_no_document_type_or_duplicate_metadata(self):
        saved = synthetic_exchange()
        original = base64.b64decode(saved["request"]["invoice"])
        saved["request"]["invoice"] = base64.b64encode(b"<!DOCTYPE Invoice>" + original).decode()
        with self.assertRaises(SubmissionStatusError):
            self.read(saved)
        self.path.write_text(json.dumps(synthetic_exchange()).replace('"http_status":', '"http_status":400,"http_status":'))
        with self.assertRaises(SubmissionStatusError):
            self.reader.status(self.ref)
