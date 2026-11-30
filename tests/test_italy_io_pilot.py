from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from hashlib import sha256
from secrets import token_hex
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch

from adapters.italy_io_pilot import CONTENT, CREATED, HOST, PILOT, AppIoPilot
from adapters.submission_status import SubmissionStatusError
from serve import BellExport


class AppIoTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)
        self.key = token_hex(16)
        self.recipient = token_hex(8).upper()
        fingerprint = sha256(self.recipient.encode("ascii")).hexdigest()
        allow_local_fixture = patch("adapters.italy_io_pilot.SANDBOX_RECIPIENT_SHA256", fingerprint)
        allow_local_fixture.start()
        self.addCleanup(allow_local_fixture.stop)
        self.service = "0" + "S" * 25
        self.identifier = "0" + "M" * 25
        self.pilot = AppIoPilot(self.key, self.service, self.directory, self.recipient)
        self.message = {"message": {"id": self.identifier, "fiscal_code": self.recipient,
                                    "sender_service_id": self.service, "content": CONTENT.copy(),
                                    "created_at": "2025-02-03T04:05:06.123Z"},
                        "status": "PROCESSED", "read_status": "READ", "notification": {"email": "SENT"}}

    def test_profile_precedes_single_submission_and_exact_created_event(self):
        with patch("adapters.italy_io_pilot.get_json") as read, patch("adapters.italy_io_pilot.HTTPSConnection") as conn:
            for allowed in (False, 1, None, "true"):
                read.return_value = {"sender_allowed": allowed}
                with self.assertRaises(SubmissionStatusError):
                    self.pilot.send_one()
                self.assertEqual(self.pilot.status(PILOT)["state"], "Not sent")
                conn.assert_not_called()
            read.return_value = {"sender_allowed": True}
            response = conn.return_value.getresponse.return_value.__enter__.return_value
            response.status, response.read.return_value = 201, json.dumps({"id": self.identifier}).encode()
            second = AppIoPilot(self.key, self.service, self.directory, self.recipient)
            with ThreadPoolExecutor(max_workers=2) as executor:
                result = list(executor.map(lambda pilot: pilot.send_one()["state"], (self.pilot, second)))
            self.assertIn("Message created", result)
            self.assertIn("A send attempt is recorded. Check its status.", result)
            read.assert_called_with(HOST, "/api/v1/profiles/" + self.recipient, api_key=self.key)
            conn.assert_called_once_with(HOST, timeout=12)
            method, path, body, headers = conn.return_value.request.call_args.args
            self.assertEqual((method, path, json.loads(body)), ("POST", "/api/v1/messages",
                             {"fiscal_code": self.recipient, "content": CONTENT, "time_to_live": 3600}))
            self.assertEqual(headers["Ocp-Apim-Subscription-Key"], self.key)
            read.return_value = self.message
            result = self.pilot.status(PILOT)
            read.assert_called_with(HOST, f"/api/v1/messages/{self.recipient}/{self.identifier}", api_key=self.key)
            self.assertEqual(result["state"], "PROCESSED")
            self.assertEqual(result["events"], [{"type": CREATED, "timestamp": "2025-02-03T04:05:06.123000+00:00"}])
            self.assertEqual(result["binding"], self.pilot.archive_binding())
            for private in (self.identifier, self.service, self.recipient, self.key, CONTENT["markdown"], "READ", "SENT"):
                self.assertNotIn(private, str(result))
            for field, wrong in (("id", "wrong"), ("fiscal_code", "another"), ("sender_service_id", "other"),
                                 ("content", {}), ("created_at", "2025-02-03"), ("created_at", "2025-02-03T04:05:07Z")):
                read.return_value = deepcopy(self.message)
                read.return_value["message"][field] = wrong
                with self.subTest(field=field), self.assertRaises(SubmissionStatusError):
                    self.pilot.status(PILOT)
            read.return_value = {**self.message, "status": "READ"}
            with self.assertRaises(SubmissionStatusError):
                self.pilot.status(PILOT)
            with self.assertRaises(ValueError):
                AppIoPilot("different-key", "0" + "T" * 25, self.directory, self.recipient)
        feed = self.directory / "feed.json"
        archive = {"schema": 1, "country": "it", "environment": "test", "organization": "test-office",
                   "items": [], "case_binding": self.pilot.archive_binding()}
        feed.write_text(json.dumps(archive))
        tracked = BellExport(feed, io_pilot=self.pilot)
        self.assertEqual(tracked.read()["environment"], "test")
        for change in ({"environment": "prod"}, {"case_binding": "a" * 64}):
            feed.write_text(json.dumps({**archive, **change}))
            with self.assertRaises(ValueError):
                tracked.read()

    def test_missing_or_other_recipient_fails_before_any_request(self):
        other = token_hex(8).upper()
        with patch("adapters.italy_io_pilot.HTTPSConnection") as connect, patch("adapters.italy_io_pilot.get_json") as read:
            for value in ("", other, self.recipient + " ", None):
                with self.assertRaisesRegex(ValueError, "GOVAPI_IT_TEST_RECIPIENT"):
                    AppIoPilot(self.key, self.service, self.directory, value)
            read.assert_not_called()
            connect.assert_not_called()

    def test_unknown_blocks_a_retry_after_restart(self):
        with patch("adapters.italy_io_pilot.get_json", return_value={"sender_allowed": True}), \
                patch("adapters.italy_io_pilot.submit", side_effect=TimeoutError) as submit:
            self.assertEqual(self.pilot.send_one()["state"], "Outcome unknown")
            restarted = AppIoPilot(self.key, self.service, self.directory, self.recipient)
            self.assertEqual(restarted.status(PILOT)["state"], "Outcome unknown")
            restarted.send_one()
            self.assertEqual(submit.call_count, 1)
            with self.assertRaises(ValueError):
                restarted.archive_binding()

    def test_separate_reader_for_existing_references(self):
        reader = MagicMock()
        pilot = AppIoPilot(self.key, self.service, self.directory, self.recipient, reader)
        self.assertIs(pilot.status("local-existing-record"), reader.status.return_value)
        reader.status.assert_called_once_with("local-existing-record")
