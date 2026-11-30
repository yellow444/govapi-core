import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from adapters.helsinki_feedback import KIND, published_feedback
from adapters.provider_status import ProviderStatusError, ProviderStatuses
from adapters.submission_status import SubmissionStatusError
from public_case_watch import HELSINKI_SOURCE, HELSINKI_URL
from serve import BellExport


class HelsinkiFeedbackTests(unittest.TestCase):
    request_id = "9" * 12
    alias = "city-case"

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "local.json"
        self.row = {"service_request_id": self.request_id, "status": "PROCESSING",
                    "updated_datetime": "2024-02-03T14:12:00+02:00", "description": "private text",
                    "address": "private location", "extended_attributes": {"name": "private author"}}

    def configure(self, aliases):
        self.path.write_text(json.dumps({"fi": aliases}), encoding="utf-8")
        return ProviderStatuses(self.path, {"fi": {"status_adapter": "suomi-qa-events"}})

    def test_public_projection_and_watch(self):
        parsed = published_feedback(json.dumps([self.row]), self.request_id)
        self.assertEqual(parsed, {"kind": KIND, "state": "PROCESSING", "events": [], "environment": "prod",
                                  "source": HELSINKI_SOURCE, "source_url": HELSINKI_URL,
                                  "updated_datetime": "2024-02-03T12:12:00Z"})
        with patch.dict(os.environ, {}, clear=True):
            providers = self.configure({self.alias: "helsinki:" + self.request_id})
        with patch.object(providers.providers["fi"][0], "status", return_value=parsed):
            self.assertEqual(providers.status("fi", self.alias), parsed)
            watch = providers.status("fi", self.alias, watch=True)
        self.assertEqual(set(watch), {"country", "environment", "code", "binding"})
        self.assertEqual(watch["code"], "processing")

    def test_reject_ambiguous_records_or_unusable_fields(self):
        for rows in ([], [self.row, self.row], [dict(self.row, service_request_id="other")],
                     [dict(self.row, status="surprise")], [dict(self.row, updated_datetime="2025-01-01")],
                     [dict(self.row, updated_datetime="2025-02-30T00:00:00Z")]):
            with self.subTest(rows=rows), self.assertRaises(SubmissionStatusError):
                published_feedback(json.dumps(rows), self.request_id)
        duplicate = json.dumps([self.row]).replace('"status":', '"status":"READY","status":')
        with self.assertRaises(SubmissionStatusError):
            published_feedback(duplicate, self.request_id)
        with self.assertRaises(ValueError):
            self.configure({self.alias: "helsinki:/escape"})

    def test_numeric_qa_retains_credentials_results_and_event_filter(self):
        qa_id = "8" * 12
        with patch.dict(os.environ, {}, clear=True), self.assertRaisesRegex(ValueError, "GOVAPI_FI_STATUS_TOKEN"):
            self.configure({"qa-message": qa_id})
        qa_environment = {"GOVAPI_FI_STATUS_TOKEN": "fixture-token", "GOVAPI_FI_STATUS_SERVICE": "fixture-service"}
        for aliases in ({"qa-message": qa_id}, {"qa-message": qa_id, self.alias: "helsinki:" + self.request_id}):
            with self.subTest(aliases=aliases), patch.dict(os.environ, qa_environment):
                providers = self.configure(aliases)
                qa = providers.providers["fi"][0]
                self.assertEqual(set(getattr(qa, "qa", qa).history), {int(qa_id)})
                event = {"type": "Receipt confirmed", "metadata": {"messageId": int(qa_id), "serviceId": "fixture-service"},
                         "eventTime": "2025-01-01T00:00:00Z"}
                pages = [{"events": [event], "continuationToken": "next"}, {"events": [], "continuationToken": ""}]
                with patch("adapters.message_status.get_json", side_effect=pages) as read:
                    self.assertEqual(providers.status("fi", "qa-message"),
                                     {"state": "Receipt confirmed", "kind": "outbound message event",
                                      "events": [{"type": "Receipt confirmed", "timestamp": event["eventTime"]}]})
                    with self.assertRaises(ProviderStatusError):
                        providers.status("fi", "qa-message", watch=True)
                    self.assertEqual(read.call_count, 2)

    def test_bell_archive_enforces_the_two_time_semantics(self):
        stamp = "2025-01-01T00:00:00+00:00"
        digest = hashlib.sha256(f"qa-message|Receipt confirmed|{stamp}".encode()).hexdigest()
        milestone = {"id": "event:qa-message:" + digest, "subject": "qa-message · Receipt confirmed", "received_at": stamp}
        observation = {"id": "watch:city-case:ready", "subject": "city-case · READY", "received_at": stamp}
        for env, item in (("test", milestone), ("prod", observation), ("test", observation), ("prod", milestone)):
            with self.subTest(env=env, item=item):
                self.path.write_text(json.dumps({"schema": 1, "country": "fi", "organization": "local-team",
                                                 "environment": env, "items": [item]}), encoding="utf-8")
                if (env == "test") == (item == milestone):
                    archive = BellExport(self.path).read()
                    self.assertEqual(archive["items"], [item])
                    self.assertEqual("source_url" in archive, env == "prod")
                else:
                    with self.assertRaises(ValueError):
                        BellExport(self.path)
