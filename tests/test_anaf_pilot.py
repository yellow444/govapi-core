from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from adapters.anaf_pilot import (AnafPilot, PILOT, UPLOAD_HEADER, STATUS_HEADER,
                                 check_invoice, matches_original)


SELLER, BUYER = "99100001", "99100002"
NS = "urn:oasis:names:specification:ubl:schema:xsd:"
NUMBER = "GOVAPI-TEST-EXAMPLE"
UPLOAD = "804001"
DOWNLOAD = "915002"


def party(role, number):
    return (f"<a:{role}><a:Party><a:PostalAddress><c:StreetName>Test street</c:StreetName>"
            "<c:CityName>Cluj-Napoca</c:CityName><c:CountrySubentity>RO-CJ</c:CountrySubentity>"
            "<a:Country><c:IdentificationCode>RO</c:IdentificationCode></a:Country></a:PostalAddress>"
            f"<a:PartyLegalEntity><c:RegistrationName>Example {role}</c:RegistrationName><c:CompanyID>RO{number}</c:CompanyID>"
            f"</a:PartyLegalEntity></a:Party></a:{role}>")


def invoice():
    return (f'<Invoice xmlns="{NS}Invoice-2" xmlns:c="{NS}CommonBasicComponents-2" '
            f'xmlns:a="{NS}CommonAggregateComponents-2"><c:CustomizationID>urn:cen.eu:en16931:2017#compliant#urn:efactura.mfinante.ro:CIUS-RO:1.0.1</c:CustomizationID>'
            f'<c:ID>{NUMBER}</c:ID><c:IssueDate>2099-02-01</c:IssueDate><c:DueDate>2099-02-02</c:DueDate>'
            '<c:InvoiceTypeCode>380</c:InvoiceTypeCode><c:DocumentCurrencyCode>RON</c:DocumentCurrencyCode>'
            + party("AccountingSupplierParty", SELLER) + party("AccountingCustomerParty", BUYER)
            + '<a:TaxTotal><c:TaxAmount currencyID="RON">0.00</c:TaxAmount><a:TaxSubtotal>'
              '<c:TaxableAmount currencyID="RON">1.00</c:TaxableAmount><c:TaxAmount currencyID="RON">0.00</c:TaxAmount>'
              '<a:TaxCategory><c:ID>O</c:ID><c:TaxExemptionReason>Not subject to VAT</c:TaxExemptionReason>'
              '<a:TaxScheme><c:ID>VAT</c:ID></a:TaxScheme></a:TaxCategory></a:TaxSubtotal></a:TaxTotal>'
              '<a:LegalMonetaryTotal><c:LineExtensionAmount currencyID="RON">1.00</c:LineExtensionAmount>'
              '<c:TaxExclusiveAmount currencyID="RON">1.00</c:TaxExclusiveAmount><c:TaxInclusiveAmount currencyID="RON">1.00</c:TaxInclusiveAmount>'
              '<c:PayableAmount currencyID="RON">1.00</c:PayableAmount></a:LegalMonetaryTotal>'
              '<a:InvoiceLine><c:ID>1</c:ID><c:InvoicedQuantity unitCode="C62">1</c:InvoicedQuantity>'
              '<c:LineExtensionAmount currencyID="RON">1.00</c:LineExtensionAmount><a:Item><c:Name>GovAPI synthetic test service</c:Name>'
              '<a:ClassifiedTaxCategory><c:ID>O</c:ID><a:TaxScheme><c:ID>VAT</c:ID></a:TaxScheme></a:ClassifiedTaxCategory>'
              '</a:Item><a:Price><c:PriceAmount currencyID="RON">1.00</c:PriceAmount></a:Price></a:InvoiceLine></Invoice>').encode()


def result_zip(document):
    output = BytesIO()
    with ZipFile(output, "w") as archive:
        archive.writestr("original.xml", document)
        archive.writestr("signature.xml", '<Signature xmlns="http://www.w3.org/2000/09/xmldsig#"/>')
    return output.getvalue()


def response(token, method, path, limit, body=None):
    if method == "POST" and path == "upload?standard=UBL&cif="+SELLER and body == invoice():
        return f'<header xmlns="{UPLOAD_HEADER[1:].split("}")[0]}" ExecutionStatus="0" index_incarcare="{UPLOAD}"/>'.encode()
    if method == "GET" and path == "stareMesaj?id_incarcare="+UPLOAD:
        return f'<header xmlns="{STATUS_HEADER[1:].split("}")[0]}" stare="ok" id_descarcare="{DOWNLOAD}"/>'.encode()
    if method == "GET" and path == "descarcare?id="+DOWNLOAD:
        return result_zip(invoice())
    raise AssertionError("Unexpected request or original")


class AnafPilotTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)
        (self.path / "invoice.xml").write_bytes(invoice())
        self.pilot = AnafPilot("local-example", self.path, SELLER, BUYER)

    def test_single_concurrent_upload_and_correct_download_reference(self):
        with patch("adapters.anaf_pilot.exchange", side_effect=response) as api:
            with ThreadPoolExecutor(2) as pool:
                list(pool.map(lambda _: self.pilot.send_one(), range(2)))
            self.assertEqual(api.call_count, 1)
            restarted = AnafPilot("local-example", self.path, SELLER, BUYER)
            self.assertEqual(restarted.reference_binding(PILOT), self.pilot.reference_binding(PILOT))
            self.assertTrue(restarted.status(PILOT)["receipt_matched"])
            self.assertEqual(api.call_count, 3)

    def test_ambiguous_upload_cannot_be_replayed(self):
        with patch("adapters.anaf_pilot.exchange", side_effect=TimeoutError) as api:
            self.pilot.send_one()
            self.pilot.send_one()
            self.assertEqual(api.call_count, 1)
            self.assertEqual(self.pilot.status(PILOT)["state"], "Upload unconfirmed")
            with self.assertRaises(ValueError):
                self.pilot.reference_binding(PILOT)

    def test_recipient_and_returned_document_binding(self):
        with self.assertRaises(ValueError):
            check_invoice(invoice(), SELLER, "99300003")
        with patch("adapters.anaf_pilot.exchange", side_effect=response):
            self.pilot.send_one()
        old = response("local", "GET", "stareMesaj?id_incarcare="+UPLOAD, 1000)
        with patch("adapters.anaf_pilot.exchange", side_effect=[old, result_zip(invoice()+b" ")]):
            result = self.pilot.status(PILOT)
            self.assertEqual(result["state"], "Invoice validated and processed")
            self.assertFalse(result["receipt_matched"])
        self.assertFalse(matches_original(b"not a ZIP", invoice()))
        (self.path / "invoice.xml").write_bytes(invoice().replace(b"-EXAMPLE", b"-OTHER"))
        with self.assertRaises(ValueError):
            AnafPilot("local", self.path, SELLER, BUYER)
