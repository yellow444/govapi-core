import base64
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch

from adapters.myinvois_pilot import HOST, PILOT, ROUTE, MyInvoisPilot, VALIDATED
from adapters.submission_status import SubmissionStatusError
from serve import BellExport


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

    def test_archived_invoice_must_match_the_local_journal_on_every_read(self):
        with patch("adapters.myinvois_pilot.HTTPSConnection", return_value=self.submit_response(202)):
            self.pilot.send_one()
        feed = self.path / "feed.json"
        source = {"schema": 1, "country": "my", "organization": "test-office", "environment": "test",
                  "items": [], "case_binding": self.pilot.archive_binding()}
        feed.write_text(json.dumps(source), encoding="utf-8")
        with patch("adapters.myinvois_pilot.get_json", side_effect=AssertionError("offline read")):
            archive = BellExport(feed, self.pilot)
            standalone = BellExport(feed)
            self.assertNotIn("case_binding", archive.read())
            self.assertEqual(archive.read(), standalone.read())
            with closing(sqlite3.connect(self.pilot.db)) as journal, journal:
                journal.execute("UPDATE invoice SET uuid='OtherSyntheticInvoice' WHERE id=1")
            with self.assertRaisesRegex(ValueError, "different"):
                archive.read()
            with self.assertRaisesRegex(ValueError, "different"):
                BellExport(feed, self.pilot)
            self.assertEqual(standalone.read()["country"], "my")
            source["case_binding"] = self.pilot.archive_binding()
            feed.write_text(json.dumps(source), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "different"):
                standalone.read()
            del source["case_binding"]
            feed.write_text(json.dumps(source), encoding="utf-8")
            for pilot in (None, self.pilot):
                with self.subTest(pilot=pilot), self.assertRaisesRegex(ValueError, "Re-export"):
                    BellExport(feed, pilot)

    def test_validation_precedes_reservation(self):
        self.invoice.write_bytes(b"{}")
        with self.assertRaises(ValueError):
            self.pilot.send_one()
        self.assertEqual(self.pilot.status(PILOT)["state"], "Not sent")

    def test_reserved_reference_cannot_be_configured_with_whitespace(self):
        config = self.path / "aliases.json"
        config.write_text(json.dumps({"my": {"other": " " + PILOT + " "}}), encoding="utf-8")
        root = Path(__file__).resolve().parents[1]
        process = subprocess.run([sys.executable, str(root / "serve.py"), "--plugin", str(root / "plugins/my.json"),
                                  "--myinvois-test-dir", str(self.path), "--status-config", str(config), "--port", "0"],
                                 env={**os.environ, "GOVAPI_MY_STATUS_TOKEN": "test-token"},
                                 capture_output=True, text=True, timeout=8)
        self.assertEqual(process.returncode, 2)
        self.assertIn("reserved", process.stderr)
