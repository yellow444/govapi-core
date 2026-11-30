import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from adapters.chicago_311 import ChicagoError, live_binding, project
from adapters.provider_status import ProviderStatuses, ProviderStatusError
from serve import BellExport


class ChicagoTests(unittest.TestCase):
    number = "SR00-" + "0" * 8
    alias = "street-repair"

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.config = Path(directory.name) / "mapping.json"
        self.row = {"sr_number": self.number, "status": "Open", "created_date": "2021-08-03T11:01:02.000",
                    "street_address": "fixture address", "latitude": 41, "legacy_record": False}

    def configure(self, entries):
        self.config.write_text(json.dumps({"us": entries}), encoding="utf-8")
        return ProviderStatuses(self.config, {"us": {"status_adapter": "uscis-sandbox"}})

    def test_saved_local_time_and_projection(self):
        ref = "chicago:saved:" + self.number
        self.config.with_name(self.number + ".json").write_text(json.dumps([self.row]), encoding="utf-8")
        with patch.dict(os.environ, {}, clear=True):
            provider = self.configure({self.alias: ref})
        result = provider.status("us", self.alias)
        self.assertEqual((result["state"], result["retrieval"], result["created_date_local"]),
                         ("Open", "saved", "2021-08-03T11:01:02"))
        for excluded in (self.number, "latitude", "fixture address", "closed_date_local"):
            self.assertNotIn(excluded, json.dumps(result))
        with self.assertRaises(ProviderStatusError):
            provider.status("us", self.alias, watch=True)

    def test_same_row_and_bounded_vocabulary(self):
        for label in ("Open", "Closed", "Canceled", "Completed"):
            raw = json.dumps([dict(self.row, status=label)])
            self.assertEqual(project(raw, self.number, "live")["state"], label)
        for rows in ([], [self.row, self.row], [dict(self.row, sr_number="another")],
                     [dict(self.row, status="Done")], [dict(self.row, closed_date="2021-02-31T23:15:00")]):
            with self.subTest(rows=rows), self.assertRaises(ChicagoError):
                project(json.dumps(rows), self.number, "live")
        with self.assertRaises(ChicagoError):
            project(json.dumps([self.row]).replace('"status":', '"status": "Closed", "status":'),
                    self.number, "live")

    def test_alias_and_existing_uscis_in_mixed_configuration(self):
        ref = "chicago:live:" + self.number
        with self.assertRaises(ValueError):
            self.configure({self.number.lower(): ref})
        with patch.dict(os.environ, {}, clear=True), self.assertRaisesRegex(ValueError, "GOVAPI_US_"):
            self.configure({self.alias: ref, "old-case": "ABC" + "0" * 10})
        with patch.dict(os.environ, {"GOVAPI_US_STATUS_CLIENT_ID": "local", "GOVAPI_US_STATUS_CLIENT_SECRET": "local"}):
            providers = self.configure({self.alias: ref, "old-case": "ABC" + "0" * 10})
        with patch.object(providers.providers["us"][0].uscis, "status", return_value={"state": "Received", "events": []}):
            self.assertEqual(providers.status("us", "old-case")["kind"], "sandbox case")
            with self.assertRaises(ProviderStatusError):
                providers.status("us", "old-case", watch=True)

    def test_case_bound_archive_after_restart(self):
        ref = "chicago:live:" + self.number
        provider = self.configure({self.alias: ref})
        with patch("adapters.chicago_311.live_row", return_value=json.dumps([self.row]).encode()) as read:
            watch = provider.status("us", self.alias, watch=True)
            read.assert_called_once_with(self.number)
        self.assertEqual(watch, {"country": "us", "environment": "prod", "binding": live_binding(ref),
                                 "code": "open"})
        feed = {"schema": 1, "country": "us", "environment": "prod", "organization": "team",
                "case_binding": [self.alias, watch["binding"]],
                "items": [{"id": f"watch:{self.alias}:{label.lower()}", "subject": f"{self.alias} · {label}",
                           "received_at": "2026-03-01T04:05:06Z"} for label in ("Open", "Completed")]}
        path = self.config.with_name("bell.json")
        path.write_text(json.dumps(feed), encoding="utf-8")
        self.assertEqual(len(BellExport(path, us_provider=provider.providers["us"]).read()["items"]), 2)
        with self.assertRaises(ValueError):
            BellExport(path)
        feed["items"].append(feed["items"][0])
        path.write_text(json.dumps(feed), encoding="utf-8")
        with self.assertRaises(ValueError):
            BellExport(path, us_provider=provider.providers["us"])
