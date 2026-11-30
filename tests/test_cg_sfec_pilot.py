from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch
from uuid import uuid4

from adapters import sfec_pilot as sfec
from adapters.submission_status import SubmissionStatusError


class SfecTests(TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.number = "GOVAPI-TEST-" + uuid4().hex
        self.niu = "SYNTHETICISSUER"
        self.key = "synthetic-only"
        self.legacy = Mock()
        self.pilot = sfec.SfecPilot(self.root, self.key, self.niu, self.number, self.legacy)
        self.uuid = str(uuid4())
        self.signature = "b3" * 32
        self.stamp = "2090-04-03T12:13:14.123+01:00"
        self.receipt = {"invoice_number": self.number, "certification_date": self.stamp, "signature": self.signature,
                        "certification_number": self.signature, "short_signature": self.signature[:20].upper(),
                        "identifier": self.signature[:20].upper(), "qr_code": "data:image/png;base64,ZmFrZQ=="}
        self.detail = {"id": self.uuid, "invoice_number": self.number, "certification_date": self.stamp,
                       "certification_status": "certified", "certification_signature": self.signature,
                       "certification_short_signature": self.signature[:20].upper(), "invoice_type": "salesInvoice",
                       "seller_niu": self.niu, "currency": "XAF", "buyer_type": "individual", "is_buyer_taxable": False,
                       "items_json": sfec.prepared_invoice(self.number, self.niu)["items"], "total_ht": "1000.00",
                       "total_ttc": "1000", "amount_due": "1000.0", "tva": "0.000"}

    def transport(self, receipt, code=201):
        connect = patch.object(sfec, "HTTPSConnection").start()
        self.addCleanup(patch.stopall)
        result = BytesIO(json.dumps(receipt).encode())
        result.status = code
        connect.return_value.getresponse.return_value = result
        return connect

    def test_atomic_claim_and_matching_number_then_uuid(self):
        connect = self.transport(self.receipt)
        self.assertEqual(self.pilot.status(sfec.PILOT)["state"], "Not sent")
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda _: self.pilot.send_one(), range(4)))
        self.assertEqual(sum(r["state"].startswith("Certification receipt") for r in results), 1)
        connect.assert_called_once_with(sfec.HOST, timeout=12)
        method, path, payload, headers = connect.return_value.request.call_args.args
        self.assertEqual((method, path, headers["X-API-Key"]), ("POST", "/api/v1/invoices", self.key))
        self.assertEqual(json.loads(payload)["invoice_id"], self.number)
        self.assertNotIn("recipient_email", json.loads(payload))
        with patch.object(sfec, "get_json", return_value=self.detail) as get:
            status = self.pilot.status(sfec.PILOT)
            self.assertEqual(get.call_args.args, (sfec.HOST, sfec.PATH + "/" + self.number))
            reloaded = sfec.SfecPilot(self.root, self.key, self.niu, self.number)
            self.assertEqual(status, reloaded.status(sfec.PILOT))
            self.assertEqual(get.call_args.args, (sfec.HOST, sfec.PATH + "/" + self.uuid))
        self.assertEqual(status["state"], "certified")
        self.assertEqual(status["events"], [{"type": sfec.CERTIFIED, "timestamp": "2090-04-03T11:13:14.123000+00:00"}])
        self.assertEqual(reloaded.archive_binding(), status["binding"])
        with self.assertRaises(ValueError):
            reloaded.archive_binding("2090-04-03T11:13:17.123000+00:00")
        for change in ({"id": str(uuid4())}, {"seller_niu": "OTHER"}, {"certification_status": "pending"},
                       {"invoice_number": self.number + "1"}, {"certification_signature": "c" * 64},
                       {"certification_date": "2090-04-03T12:00:00Z"}, {"certification_short_signature": "bad"},
                       {"buyer_type": "business"}, {"items_json": []}, {"amount_due": "999.99"}):
            with self.subTest(change=list(change)), patch.object(sfec, "get_json", return_value={**self.detail, **change}):
                with self.assertRaises(SubmissionStatusError):
                    reloaded.status(sfec.PILOT)

    def test_unknown_outcome_never_reposts_or_adopts_another_invoice(self):
        connect = self.transport({**self.receipt, "invoice_number": self.number + "1"})
        self.assertEqual(self.pilot.send_one()["state"], "Outcome unknown")
        restart = sfec.SfecPilot(self.root, self.key, self.niu, self.number)
        restart.send_one()
        with patch.object(sfec, "get_json") as get:
            self.assertEqual(restart.status(sfec.PILOT)["state"], "Outcome unknown")
            get.assert_not_called()
        connect.assert_called_once()
        with self.assertRaises(ValueError):
            restart.archive_binding()

    def test_conflict_is_never_inferred_as_certification(self):
        connect = self.transport({}, 409)
        status = self.pilot.send_one()["state"]
        self.assertIn("409", status)
        self.assertEqual(self.pilot.status(sfec.PILOT)["state"], status)
        self.pilot.send_one()
        connect.assert_called_once()

    def test_existing_reader_and_private_journal_identity(self):
        self.assertIs(self.pilot.status(self.uuid), self.legacy.status.return_value)
        self.legacy.status.assert_called_once_with(self.uuid)
        for niu, number in (("DIFFERENT", self.number), (self.niu, "GOVAPI-TEST-" + uuid4().hex)):
            with self.assertRaises(ValueError):
                sfec.SfecPilot(self.root, self.key, niu, number)
        with self.assertRaises(ValueError):
            sfec.SfecPilot(self.root, self.key, self.niu, "../outside")

    def test_unverified_signature_alias_or_time_is_rejected(self):
        for key, value in (("signature", "not-a-sfec-signature"), ("certification_number", "another"),
                           ("identifier", "different"), ("certification_date", "2090-04-03"),
                           ("qr_code", "https://example.org/image")):
            with self.subTest(key=key):
                receipt = deepcopy(self.receipt)
                receipt[key] = value
                self.transport(receipt)
                with self.assertRaises(ValueError):
                    sfec.submit(self.key, sfec.prepared_invoice(self.number, self.niu))
