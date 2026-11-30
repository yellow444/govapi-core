from concurrent.futures import ThreadPoolExecutor
from email.message import Message
import io
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest
from unittest.mock import patch

from adapters import hmrc_vat as vat


class Reply(io.BytesIO):
    def __init__(self, status, fields):
        super().__init__(json.dumps(fields).encode())
        self.status = status
        self.headers = Message()
        self.headers["Content-Type"] = "application/json"


class VatTest(unittest.TestCase):
    def setUp(self):
        self.directory = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, {"GOVAPI_GB_HMRC_TEST_TOKEN": "synthetic",
            "GOVAPI_GB_HMRC_TEST_VRN": "9" * 9, "GOVAPI_GB_HMRC_TEST_PERIOD": "#Z91"}))
        self.pilot = vat.VatSandbox(self.directory)
        self.calls = []
        self.saved = None
        self.barrier = None
        self.unknown = False
        self.stamp = "2025-10-14T07:30:00+00:00"
        self.enterContext(patch.object(vat, "client_headers", return_value={"Gov-Client-Connection-Method": "DESKTOP_APP_DIRECT"}))
        owner = self
        class Connection:
            def __init__(self, host, timeout):
                owner.assertEqual(host, "test-api.service.hmrc.gov.uk")
            def request(self, method, path, body, headers):
                owner.assertEqual(headers["Authorization"], "Bearer synthetic")
                owner.assertEqual(headers["Accept"], "application/vnd.hmrc.1.0+json")
                owner.calls.append(method)
                base = "/organisations/vat/" + "9"*9 + "/returns"
                if method == "GET":
                    owner.assertEqual(path, base + "/%23Z91")
                    self.response = Reply(200, owner.saved) if owner.saved is not None else Reply(404, {"code": "NOT_FOUND"})
                    if owner.barrier:
                        owner.barrier.wait(timeout=3)
                else:
                    owner.assertEqual((method, path), ("POST", base))
                    owner.saved = json.loads(body)
                    owner.assertIs(owner.saved.pop("finalised"), True)
                    if owner.unknown:
                        raise OSError
                    self.response = Reply(201, {"processingDate": owner.stamp, "formBundleNumber": "7" * 12})
            def getresponse(self):
                return self.response
            def close(self):
                pass
        self.enterContext(patch.object(vat, "HTTPSConnection", Connection))

    def test_confirmed_send_readback_restart_and_isolation(self):
        self.assertEqual(self.pilot.status()["state"], "Ready")
        posted = self.pilot.send_one()
        self.assertEqual(posted["state"], "Sandbox accepted return")
        second = vat.VatSandbox(self.directory)
        with self.assertRaises(vat.VatError):
            second.send_one()
        with self.assertRaises(KeyError):
            second.status("other-case")
        result = second.status(posted["operation"])
        self.assertEqual(result["state"], vat.MATCHED)
        self.assertEqual(result["events"], [{"type": vat.EVENT, "timestamp": self.stamp}])
        self.assertNotIn("7"*12, str(result))
        for field, wrong in (("periodKey", "WRNG"), ("totalVatDue", 11), ("totalAcquisitionsExVAT", False)):
            with self.subTest(field=field), patch.dict(self.saved, {field: wrong}), self.assertRaises(vat.VatError):
                second.status()
        self.assertEqual(self.calls.count("POST"), 1)
        with patch.dict(os.environ, {"GOVAPI_GB_HMRC_TEST_PERIOD": "X777"}), self.assertRaises(ValueError):
            vat.VatSandbox(self.directory)

    def test_lost_receipt_has_no_processing_time(self):
        self.unknown = True
        self.assertEqual(self.pilot.send_one()["state"], "Submission outcome unknown")
        self.assertEqual(self.pilot.status()["events"], [])
        with self.assertRaises(vat.VatError):
            self.pilot.send_one()
        self.assertEqual(self.calls.count("POST"), 1)

    def test_preexisting_period_stops_before_post(self):
        self.saved = dict(vat.BOXES, periodKey="#Z91")
        with self.assertRaises(vat.VatError):
            self.pilot.send_one()
        self.assertEqual(self.calls, ["GET"])

    def test_concurrent_confirmation_one_post(self):
        self.barrier = Barrier(2)
        def send():
            try:
                return self.pilot.send_one()["state"]
            except vat.VatError:
                return None
        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(lambda _: send(), range(2)))
        self.assertEqual(results.count("Sandbox accepted return"), 1)
        self.assertEqual(self.calls.count("POST"), 1)
