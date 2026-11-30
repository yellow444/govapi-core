import base64
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch
from uuid import uuid4

from adapters.norway_correspondence import CONTENT, ORG, PATH, PILOT, PUBLISHED, WITHHELD, CorrespondencePilot
from adapters.submission_status import SubmissionStatusError
from serve import BellExport


def synthetic_org(prefix):
    for i in range(100):
        stem = prefix + str(i).zfill(7)
        check = -sum(int(d) * w for d, w in zip(stem, (3, 2, 7, 6, 5, 4, 3, 2))) % 11
        if check < 10:
            return stem + str(check)


class AltinnTest(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)
        payload = base64.urlsafe_b64encode(b'{"scope":"altinn:correspondence.write"}').decode().rstrip("=")
        self.token = "fixture." + payload + ".signature"
        self.owner, self.recipient = synthetic_org("9"), synthetic_org("2")
        self.options = (self.directory, self.token, "fixture-resource", self.owner, self.recipient)
        self.reader = Mock()
        self.pilot = CorrespondencePilot(*self.options, existing_reader=self.reader)
        self.case = str(uuid4())
        self.key = None
        self.posts = 0
        self.stamp = "2026-01-04T16:00:00+00:00"
        self.reply = {"correspondenceId": self.case, "sender": ORG + self.owner, "recipient": ORG + self.recipient,
                      "resourceId": "fixture-resource", "status": "Published", "content": WITHHELD,
                      "statusHistory": [{"status": "Published", "statusChanged": self.stamp}]}
        self.transport = patch("adapters.norway_correspondence.exchange", side_effect=self.exchange).start()
        self.addCleanup(patch.stopall)

    def exchange(self, token, method, path, payload=None):
        self.assertEqual(token, self.token)
        if method == "POST":
            self.assertEqual(path, PATH)
            self.posts += 1
            self.key = payload["idempotentKey"]
            self.assertEqual(payload, {"idempotentKey": self.key, "recipients": [ORG + self.recipient],
                                       "existingAttachments": [], "correspondence": {
                                           "resourceId": "fixture-resource", "sendersReference": "govapi-" + self.key,
                                           "content": CONTENT}})
            self.reply["sendersReference"] = "govapi-" + self.key
            raise SubmissionStatusError("lost receipt")
        self.assertEqual(method, "GET")
        if path.startswith(PATH + "?"):
            self.assertEqual(path, PATH + "?resourceId=fixture-resource&role=Sender&idempotentKey=" + self.key)
            return {"ids": [self.case]}
        self.assertEqual(path, PATH + "/" + self.case + "/details")
        return self.reply

    def test_lost_receipt_recovery_concurrency_and_restart(self):
        self.assertEqual(self.pilot.status(PILOT)["state"], "Not sent")
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(lambda i: self.pilot.send_one()["state"], range(2)))
        self.assertEqual(self.posts, 1)
        self.assertIn("A send attempt is recorded. Check its status.", outcomes)
        restarted = CorrespondencePilot(*self.options)
        self.reply.update(status="Initialized", content=CONTENT, statusHistory=[])
        self.assertEqual(restarted.status(PILOT)["events"], [])
        self.reply.update(status="Fetched", content=WITHHELD,
                          statusHistory=[{"status": "Published", "statusChanged": self.stamp}])
        expected = [{"type": PUBLISHED, "timestamp": self.stamp}]
        self.assertEqual(restarted.status(PILOT)["events"], expected)
        self.assertEqual(self.pilot.status(PILOT)["events"], expected)
        self.assertEqual(self.posts, 1)
        original = deepcopy(self.reply)
        for field, value in (("correspondenceId", str(uuid4())), ("recipient", ORG + self.owner),
                             ("sender", ORG + self.recipient), ("resourceId", "other"),
                             ("sendersReference", "another"), ("status", "other"), ("content", {}),
                             ("statusHistory", []), ("statusHistory", original["statusHistory"] * 2),
                             ("statusHistory", [{"status": "Published", "statusChanged": "2026-01-01T00:00:00Z"}])):
            self.reply = {**original, field: value}
            with self.subTest(field=field), self.assertRaises(SubmissionStatusError):
                self.pilot.status(PILOT)
        self.assertIs(self.pilot.status("existing-dialog"), self.reader.status.return_value)
        self.reader.status.assert_called_once_with("existing-dialog")

    def test_recovered_id_requires_matching_details_before_binding(self):
        self.pilot.send_one()
        self.reply.update(recipient=ORG + self.owner)
        with self.assertRaises(SubmissionStatusError):
            self.pilot.status(PILOT)
        with self.assertRaises(ValueError):
            self.pilot.archive_binding()
        self.reply.update(recipient=ORG + self.recipient)
        result = self.pilot.status(PILOT)
        feed = self.directory / "feed.json"
        metadata = {"schema": 1, "country": "no", "organization": "test-office", "environment": "test", "items": []}
        feed.write_text(json.dumps({**metadata, "case_binding": result["binding"]}))
        bound = BellExport(feed, no_pilot=self.pilot)
        self.assertNotIn("case_binding", bound.read())
        feed.write_text(json.dumps({**metadata, "case_binding": "a" * 64}))
        with self.assertRaises(ValueError):
            bound.read()

    def test_invalid_role_foreign_journal_and_non_test_recipient(self):
        for i, value in ((1, "recipient-token"), (2, "migratedcorrespondence-legacy"), (4, synthetic_org("8"))):
            options = list(self.options)
            options[i] = value
            with self.assertRaises(ValueError):
                CorrespondencePilot(*options)
        self.transport.assert_not_called()
        self.pilot.send_one()
        with self.assertRaises(ValueError):
            CorrespondencePilot(*self.options[:2], "other-resource", *self.options[3:])
