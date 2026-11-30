import base64
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

from adapters.belarus_spt_import import ImportReceipt, NS, STATE, binding
from adapters.submission_status import SubmissionStatusError


class BelarusImportReceiptTest(unittest.TestCase):
    def setUp(self):
        private = tempfile.TemporaryDirectory()
        self.addCleanup(private.cleanup)
        self.root = Path(private.name)
        self.reader = ImportReceipt(self.root)
        self.taxpayer = "0" * 9
        self.record = "37"
        self.stamp = "2024-12-31 16:02:59"
        self.info = {"type": "LetterTraceabilityImport", "unp": self.taxpayer, "StatusCode": "6",
                     "RecordId": self.record, "DocumentReplyDateTime": self.stamp}

    def envelope(self, info):
        root = ET.Element(NS + "ServerResponse")
        ET.SubElement(root, NS + "ResponseInfo", info)
        xml = base64.b64encode(ET.tostring(root)).decode()
        return {"Result": {"ResultCode": 0}, "StatusCode": "6", "RecordId": int(self.record),
                "DocumentReply": {"DocumentReplyDateTime": self.stamp, "Reply": xml}}

    def save(self, body):
        raw = json.dumps(body).encode()
        (self.root / "receipt.json").write_bytes(raw)
        return "|".join(("spt-import", "specimen", "receipt", self.taxpayer, self.record, sha256(raw).hexdigest()))

    def test_receipt_requires_both_record_numbers_and_returns_only_public_fields(self):
        ref = self.save(self.envelope(self.info))
        value = self.reader.status(ref)
        self.assertEqual(value["state"], STATE)
        self.assertEqual(value["receipt_time_local"], self.stamp)
        self.assertEqual(value["environment_source"], "operator-declared")
        self.assertEqual(value["events"], [])
        self.assertNotIn(self.taxpayer, json.dumps(value))
        self.assertNotIn("RecordId", json.dumps(value))
        self.assertNotEqual(binding(ref), binding(ref.replace("|specimen|", "|test|")))
        (self.root / "receipt.json").write_bytes(b"{}")
        with self.assertRaises(SubmissionStatusError):
            self.reader.status(ref)

    def test_mismatched_taxpayer_method_receipt_time_or_record_rejected(self):
        for key, wrong in (("unp", "1" * 9), ("UNP", self.taxpayer), ("StatusCode", "5"), ("RecordId", "38"),
                           ("type", "LetterTraceabilityStocktake"), ("DocumentReplyDateTime", "2024-12-31 16:03:00")):
            with self.subTest(key=key):
                ref = self.save(self.envelope({**self.info, key: wrong}))
                with self.assertRaises(SubmissionStatusError):
                    self.reader.status(ref)

    def test_unsuccessful_outer_envelope_and_invalid_xml_are_rejected(self):
        good = self.envelope(self.info)
        for parent, key, wrong in ((None, "RecordId", "38"), (None, "StatusCode", "5"), ("Result", "ResultCode", False),
                                   ("DocumentReply", "Reply", "invalid"), ("DocumentReply", "Reply",
                                    base64.b64encode(b"<!DOCTYPE x><x/>").decode())):
            with self.subTest(key=key, wrong=wrong):
                changed = deepcopy(good)
                (changed[parent] if parent else changed)[key] = wrong
                with self.assertRaises(SubmissionStatusError):
                    self.reader.status(self.save(changed))

    def test_official_table_spelling_and_private_directory_boundary(self):
        attrs = {**self.info, "type": "LETTERTRACEABILITYIMPORT"}
        attrs["UNP"] = attrs.pop("unp")
        self.assertEqual(self.reader.status(self.save(self.envelope(attrs)))["state"], STATE)
        (self.root / ".git").mkdir()
        with self.assertRaises(ValueError):
            ImportReceipt(self.root)
        with self.assertRaises(ValueError):
            binding("spt-import|specimen|../receipt|invalid")

    def test_core_archive_matches_original_time_and_declared_environment(self):
        from adapters.belarus_taxpayer import BelarusRecords, case_binding
        from public_case_watch import BY_SPT_URL
        from serve import BellExport

        ref = self.save(self.envelope(self.info))
        provider = (BelarusRecords(self.root), None, "", {"my-import": ref})
        feed = {"schema": 1, "country": "by", "organization": "office", "environment": "specimen",
                "environment_source": "operator-declared", "case_binding": ["my-import", case_binding(ref)]}
        item = {"id": "spt-import:my-import:20241231160259", "subject": f"my-import · {STATE}",
                "received_at": "2025-01-02T00:00:00+00:00"}
        path = self.root / "feed.json"
        def load(context, notice):
            path.write_text(json.dumps({**context, "items": [notice]}), encoding="utf-8")
            return BellExport(path, by_provider=provider).read()

        self.assertEqual(load(feed, item)["source_url"], BY_SPT_URL)
        for context, notice in (({**feed, "environment": "prod"}, item),
                                ({**feed, "environment_source": "provider-confirmed"}, item),
                                (feed, {**item, "id": "spt-import:my-import:20241231160258"}),
                                (feed, {**item, "id": "grp-taxpayer:my-import:2001-01-01"})):
            with self.subTest(), self.assertRaises(ValueError):
                load(context, notice)
