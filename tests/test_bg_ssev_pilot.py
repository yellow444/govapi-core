from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
import unittest
from unittest.mock import patch

from adapters.bg_delivery import BulgarianDelivery, BulgarianDeliveryError
from adapters.bg_pilot import ALIAS, OPENED, PILOT, SsevPilot
from serve import BellExport


CERT = "a" * 40
BULSTAT = "990000001"
SUBJECT = "22222222-4444-4444-9999-333333333333"
ID = "2519753"


class SsevPilotTests(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.stub = patch.object(BulgarianDelivery, "__init__", return_value=None)
        self.stub.start()
        self.addCleanup(self.stub.stop)
        self.pilot = self.load()

    def load(self, subject=SUBJECT):
        return SsevPilot(CERT, self.directory.name, BULSTAT, subject)

    def test_pending_preflight_can_retry_but_uncertain_send_survives_restart(self):
        with patch.object(self.pilot, "call", return_value="unmatched") as failed:
            with self.assertRaises(BulgarianDeliveryError):
                self.pilot.send_one()
            failed.assert_called_once_with("recipient", BULSTAT, SUBJECT)
        with patch.object(self.pilot, "call", side_effect=["matched", BulgarianDeliveryError]):
            self.assertIn("unconfirmed", self.pilot.send_one()["state"])
        restored = self.load()
        with patch.object(restored, "call") as network:
            self.assertIn("already recorded", restored.send_one()["state"])
            self.assertEqual(restored.status(PILOT)["state"], "Send unconfirmed")
            network.assert_not_called()
        with self.assertRaises(ValueError):
            self.load(subject=SUBJECT.replace("2222", "4444"))

    def test_concurrent_confirmations_issue_one_message_and_match_same_id(self):
        sent = []
        lock = Lock()
        def exchange(op, *args):
            if op == "recipient":
                self.assertEqual(args, (BULSTAT, SUBJECT))
                return "matched"
            self.assertEqual(op, "send")
            self.assertEqual(args[0], BULSTAT)
            with lock:
                sent.append(args[1])
            return ID
        with patch.object(self.pilot, "call", side_effect=exchange):
            with ThreadPoolExecutor(max_workers=4) as pool:
                outputs = list(pool.map(lambda _: self.pilot.send_one()["state"], range(4)))
        self.assertEqual(len(sent), 1)
        self.assertEqual(sum("assigned" in result for result in outputs), 1)
        self.assertRegex(sent[0], r"^[0-9a-f]{32}$")
        restored = self.load()
        opened = "2099-12-11T12:13:14.1234567"
        with patch.object(restored, "call", side_effect=["Sent", OPENED+"\n"+opened, OPENED+"\n"+opened+"Z"]) as read:
            self.assertEqual(restored.status(PILOT)["state"], "Sent")
            self.assertEqual(restored.status(PILOT)["opened_at"], opened)
            with self.assertRaises(BulgarianDeliveryError):
                restored.status(PILOT)
            self.assertTrue(all(event.args == ("read", ID, SUBJECT, sent[0]) for event in read.call_args_list))
        self.assertEqual(restored.archived_opening(), opened)
        self.assertEqual(restored.reference_binding(PILOT), self.pilot.reference_binding(PILOT))
        self.assertNotIn(ID, restored.reference_binding(PILOT))

    def test_feed_requires_original_journal_and_provider_opening(self):
        stamp = "2099-12-11T12:13:14"
        with patch.object(self.pilot, "call", side_effect=["matched", ID, OPENED + "\n" + stamp]):
            self.pilot.send_one()
            self.pilot.status(PILOT)
        feed = {"schema": 1, "country": "bg", "organization": "office", "environment": "test",
                "case_binding": [ALIAS, self.pilot.reference_binding(PILOT)],
                "items": [{"id": f"ssev:{ALIAS}:opened", "subject": f"{ALIAS} · {OPENED} · {stamp}",
                           "received_at": "2099-12-11T12:20:00+00:00"}]}
        path = Path(self.directory.name) / "feed.json"
        path.write_text(json.dumps(feed), encoding="utf-8")
        archive = BellExport(path, ssev_pilot=self.load())
        self.assertEqual(archive.read()["items"], feed["items"])
        with TemporaryDirectory() as second:
            other = SsevPilot(CERT, second, BULSTAT, SUBJECT)
            with patch.object(other, "call", side_effect=["matched", ID]):
                other.send_one()
            with self.assertRaises(ValueError):
                BellExport(path, ssev_pilot=other)
        feed["items"][0]["subject"] += "Z"
        path.write_text(json.dumps(feed), encoding="utf-8")
        with self.assertRaises(ValueError):
            archive.read()
        with patch.object(self.pilot, "call", return_value="Sent"):
            with self.assertRaises(BulgarianDeliveryError):
                self.pilot.status(PILOT)

    def test_legacy_uses_sender_read_only(self):
        with patch.object(self.pilot, "call", return_value="Sent") as helper:
            self.assertEqual(self.pilot.status(ID), {"state":"Sent", "events":[]})
            helper.assert_called_once_with(ID)
