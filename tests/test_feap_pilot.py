from base64 import b64encode
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from uuid import uuid4

from adapters import feap_pilot as feap
from adapters.portugal_feap import CAC, CBC, DOCUMENT_STATUS
from adapters.submission_status import SubmissionStatusError


SELLER, BUYER = "PT" + "1" * 9, "PT" + "2" * 9
NUMBER, DAY = "FT GOVAPI/1", "2099-02-01"
PROFILE = "urn:cen.eu:en16931:2017#compliant#urn:feap.gov.pt:CIUS-PT:1.0.0."
NS = f'xmlns:a="{CAC[1:-1]}" xmlns:c="{CBC[1:-1]}"'


def party(vat):
    return (f"<a:PartyTaxScheme><c:CompanyID>{vat}</c:CompanyID><a:TaxScheme><c:ID>VAT</c:ID>"
            "</a:TaxScheme></a:PartyTaxScheme>")


def invoice():
    # Shape-only fixture. The operator signs the original before starting Core.
    return (f'<Invoice xmlns="{feap.INVOICE[1:].split("}")[0]}" {NS} xmlns:e="{feap.EXT[1:-1]}" '
            f'xmlns:d="{feap.DS[1:-1]}" xmlns:x="{feap.XA[1:-1]}"><e:UBLExtensions><e:UBLExtension>'
            '<e:ExtensionContent><d:Signature><d:SignedInfo><d:Reference/></d:SignedInfo><d:SignatureValue>fixture</d:SignatureValue>'
            '<d:Object><x:QualifyingProperties><x:SignedProperties/></x:QualifyingProperties></d:Object></d:Signature>'
            '</e:ExtensionContent></e:UBLExtension></e:UBLExtensions>'
            f'<c:CustomizationID>{PROFILE}</c:CustomizationID><c:ID>{NUMBER}</c:ID><c:IssueDate>{DAY}</c:IssueDate>'
            '<c:InvoiceTypeCode>380</c:InvoiceTypeCode><c:DocumentCurrencyCode>EUR</c:DocumentCurrencyCode>'
            f'<a:AccountingSupplierParty><a:Party>{party(SELLER)}</a:Party></a:AccountingSupplierParty>'
            f'<a:AccountingCustomerParty><a:Party>{party(BUYER)}</a:Party></a:AccountingCustomerParty>'
            '<a:InvoiceLine><a:Item><c:Name>GovAPI synthetic test service</c:Name></a:Item></a:InvoiceLine></Invoice>').encode()


def queue_files(folder, *, buyer=BUYER, seller=SELLER, number=NUMBER, code="11", message_id="local-message", aliases=1):
    xml = (f'<DocumentStatus xmlns="{DOCUMENT_STATUS[1:].split("}")[0]}" {NS}><c:CustomizationID>urn:feap.gov.pt:MSGSTS_CIUS-PT:1.2.0</c:CustomizationID>'
           f'<c:IssueDate>2099-02-02</c:IssueDate><a:SenderParty>{party(buyer)}</a:SenderParty><a:ReceiverParty>{party(seller)}</a:ReceiverParty>'
           f'<a:DocumentResponse><a:Response><c:ResponseCode>{code}</c:ResponseCode></a:Response><a:DocumentReference><c:ID>{number}</c:ID>'
           f'<c:IssueDate>{DAY}</c:IssueDate><c:DocumentTypeCode>380</c:DocumentTypeCode></a:DocumentReference></a:DocumentResponse></DocumentStatus>')
    row = {"Receiver": SELLER, "Sender": "FEAP_PT", "MessageId": "local-message", "Status": "QUEUE"}
    for filename, data in (("queued.json", {"MessageIds": [row] * aliases}),
                           ("message.json", {**row, "MessageId": message_id, "ContentType": "application/xml",
                                             "Base64Data": b64encode(xml.encode()).decode()})):
        (folder / filename).write_text(json.dumps({"ResultCode": 200, "IsValid": True, "Errors": [], "ResultData": data}), encoding="utf-8")


class FeapPilotTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        (self.folder / "invoice.xml").write_bytes(invoice())
        self.pilot = feap.FeapPilot("local-token", self.folder, SELLER, BUYER)

    def test_repeated_send_reserved_once_across_workers_and_bound_to_original(self):
        guid = str(uuid4())
        with patch.object(self.pilot, "request", return_value=guid.encode()) as call:
            with ThreadPoolExecutor(max_workers=2) as pool:
                list(pool.map(lambda _: self.pilot.send_one(), range(2)))
        call.assert_called_once_with("POST", "async/plain/ProcessDocument/country/PT/INVOICE/false", invoice())
        with patch.object(self.pilot, "request", return_value=json.dumps({str(uuid4()): "FINISHED"}).encode()):
            self.assertEqual(self.pilot.status(feap.PILOT)["state"], "Processing result unconfirmed")
        with patch.object(self.pilot, "request", return_value=json.dumps({guid.upper(): "Finished"}).encode()) as call:
            self.assertEqual(self.pilot.status(feap.PILOT)["state"], feap.PROCESS["finished"])
            call.assert_called_once_with("GET", "AsyncProcessesMonitor/processDocument/result/" + guid)
        (self.folder / "invoice.xml").write_bytes(invoice() + b" ")
        with self.assertRaises(ValueError):
            feap.FeapPilot("local-token", self.folder, SELLER, BUYER)

    def test_transport_failure_requires_reconciliation(self):
        with patch.object(self.pilot, "request", side_effect=SubmissionStatusError) as call:
            self.assertIn("unconfirmed", self.pilot.send_one()["state"])
            self.pilot.send_one()
            call.assert_called_once()
        with self.assertRaises(ValueError):
            self.pilot.binding(feap.PILOT)

    def test_join_both_queue_responses_and_original_invoice(self):
        self.assertEqual(self.pilot.queue_status(), {})
        queue_files(self.folder)
        self.assertEqual(self.pilot.queue_status(), {"message_status": "Processed by buyer", "message_date": "2099-02-02",
                                                    "message_source": feap.QUEUE_SOURCE})
        for mismatched in ({"number": "FT GOVAPI/2"}, {"buyer": SELLER}, {"seller": BUYER}, {"code": "unknown"},
                           {"message_id": "foreign"}, {"aliases": 2}):
            with self.subTest(mismatched):
                queue_files(self.folder, **mismatched)
                self.assertEqual(self.pilot.queue_status(), {"message_status": "Queue message unconfirmed"})
