import gzip
import json
import unittest
from unittest.mock import patch

from adapters.liberia_award import LiberiaAward, read_tender
from adapters.submission_status import SubmissionStatusError


class LiberiaTenderTests(unittest.TestCase):
    def setUp(self):
        stamp = "2026-12-01T14:00:00Z"
        self.tender = {"id": "303292", "status": "active", "tenderPeriod": {"endDate": stamp},
                       "documents": [{"id": "2", "title": "Scope"}, {"id": "1"}],
                       "amendments": [{"id": "303292 - 123", "date": stamp,
                                       "releaseID": "ocds-dwjm7l-303292-123-tenderAmendment"}]}
        self.release = {"ocid": "ocds-dwjm7l-303292", "tag": ["compiled"], "initiationType": "tender",
                        "date": stamp, "tender": self.tender}

    def test_exact_lookup_and_metadata(self):
        raw = gzip.compress(json.dumps(self.release).encode())
        with patch("adapters.liberia_award.download_archive", return_value=raw):
            result = LiberiaAward(None).status("303292")
        self.assertEqual(result["tender"]["amendments"], self.tender["amendments"])
        self.tender["documents"].reverse()
        self.assertEqual(result["observation"], read_tender(self.release)["observation"])
        self.tender["documents"][1]["title"] = "Revised scope"
        self.assertNotEqual(result["observation"], read_tender(self.release)["observation"])

    def test_reject_ambiguous_mismatched_and_truncated_archives(self):
        raw = json.dumps(self.release).encode()
        self.tender["id"] = "303293"
        for data in (gzip.compress(raw + b"\n" + raw), gzip.compress(json.dumps(self.release).encode()),
                     gzip.compress(raw)[:-4]):
            with patch("adapters.liberia_award.download_archive", return_value=data):
                with self.assertRaises(SubmissionStatusError):
                    LiberiaAward(None).status("303292")
