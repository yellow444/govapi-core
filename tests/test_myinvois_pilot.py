import base64
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch

from adapters.myinvois_pilot import HOST, PILOT, ROUTE, MyInvoisPilot, VALIDATED
from adapters.submission_status import SubmissionStatusError


INVOICE = {"_D": "urn:oasis:names:specification:ubl:schema:xsd:Invoice-2",
           "Invoice": [{"ID": [{"_": "SYNTHETIC"}], "InvoiceTypeCode": [{"_": "01"}]}]}


class MyInvoisTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)
        self.invoice = self.path / "invoice.json"
        self.invoice.write_bytes(json.dumps(INVOICE).encode())
        self.pilot = MyInvoisPilot("test-token", self.path)

    def submit_response(self, code, document_number="SYNTHETIC"):
        result = {"submissionUid": "TestBatch", "acceptedDocuments": [{"uuid": "TestInvoice", "invoiceCodeNumber": document_number}],
                  "rejectedDocuments": []}
        wire = MagicMock()
        response = wire.getresponse.return_value.__enter__.return_value
        response.status = code
        response.read.return_value = json.dumps(result).encode()
        return wire

    def test_exact_bytes_and_only_one_submission_across_connections(self):
        wire = self.submit_response(202)
        second = MyInvoisPilot("test-token", self.path)
        with patch("adapters.myinvois_pilot.HTTPSConnection", return_value=wire) as connect:
            with ThreadPoolExecutor(2) as pool:
                states = list(pool.map(lambda pilot: pilot.send_one()["state"], (self.pilot, second)))
        connect.assert_called_once_with(HOST, timeout=20)
        self.assertIn("Accepted for processing", states)
        method, route, encoded, headers = wire.request.call_args.args
        self.assertEqual((method, route), ("POST", ROUTE))
        doc, = json.loads(encoded)["documents"]
        self.assertEqual(base64.b64decode(doc["document"]), self.invoice.read_bytes())
        self.assertEqual(doc["documentHash"], sha256(self.invoice.read_bytes()).hexdigest())
        self.assertEqual(headers["Authorization"], "Bearer test-token")
        record = {"submissionUid": "TestBatch", "uuid": "TestInvoice", "internalId": "SYNTHETIC",
                  "status": "Valid", "dateTimeValidated": "2026-01-02T03:04:05Z"}
        payload = {"submissionUid": "TestBatch", "documentCount": 1, "documentSummary": [record]}
        with patch("adapters.myinvois_pilot.get_json", return_value=payload):
            self.assertEqual(second.status(PILOT)["events"], [{"type": VALIDATED, "timestamp": "2026-01-02T03:04:05+00:00"}])
            for field in ("uuid", "internalId", "submissionUid", "dateTimeValidated"):
                with self.subTest(field=field), patch.dict(record, {field: "other"}), self.assertRaises(SubmissionStatusError):
                    second.status(PILOT)

    def test_unknown_or_unmatched_receipt_is_never_resent(self):
        with patch("adapters.myinvois_pilot.HTTPSConnection", return_value=self.submit_response(202, "wrong")) as connect:
            self.assertEqual(self.pilot.send_one()["state"], "Outcome unknown")
            self.assertEqual(self.pilot.status(PILOT)["state"], "Outcome unknown")
            MyInvoisPilot("new-token", self.path).send_one()
            self.assertEqual(connect.call_count, 1)

    def test_validation_precedes_reservation(self):
        self.invoice.write_bytes(b"{}")
        with self.assertRaises(ValueError):
            self.pilot.send_one()
        self.assertEqual(self.pilot.status(PILOT)["state"], "Not sent")
