import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from adapters.japan_egov import HOST, JapanEgovVerification, notice_binding
from adapters.submission_status import SubmissionStatusError
from serve import BellExport


NUMBER = "7" * 17
REFERENCE = NUMBER + "|2"
CASE = {"arrive_id": NUMBER, "status": "審査中（補正待ち）", "applicant_name": "private name",
        "notice_list": [{"notice_sub_id": 2, "issue_date": "2026-01-18 09:07:32", "notice_sentence": "private notice"}]}


class JapanEgovTests(unittest.TestCase):
    def read(self, case, ref=REFERENCE):
        with patch("adapters.japan_egov.get_json", return_value={"results":case}) as request:
            result = JapanEgovVerification("verification-token").status(ref)
            request.assert_called_once_with(HOST, "/shinsei/v2/apply/" + NUMBER, "verification-token")
            return result

    def test_single_case_and_selected_notice(self):
        self.assertEqual(self.read(CASE), {"environment":"test", "state":"Under review, correction requested",
                                          "selected_notice_listed":True, "notice_issue_date":"2026-01-18", "events":[]})
        self.assertNotIn("selected_notice_listed", self.read(CASE, NUMBER))
        self.assertFalse(self.read(CASE, NUMBER+"|3")["selected_notice_listed"])
        self.assertFalse(self.read({**CASE, "notice_list":[]})["selected_notice_listed"])
        case_without_list = {key:value for key,value in CASE.items() if key != "notice_list"}
        self.assertFalse(self.read({**case_without_list, "notice_count":0})["selected_notice_listed"])
        with self.assertRaises(SubmissionStatusError):
            self.read({**case_without_list, "notice_count":1})
        for updates in ({"arrive_id":"8"*17}, {"status":"unknown"}, {"notice_list":[*CASE["notice_list"]]*2},
                        {"notice_list":[{"notice_sub_id":2,"issue_date":"not a date"}]}):
            with self.subTest(updates=updates), self.assertRaises(SubmissionStatusError):
                self.read({**CASE, **updates})

    def test_archive_checks_the_configured_notice_offline(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "archive.json"
            feed = {"country":"jp", "environment":"test", "schema":1, "organization":"test-office",
                    "case_binding":["local-case", notice_binding(REFERENCE)], "items":[]}
            path.write_text(json.dumps(feed), encoding="utf-8")
            archive = BellExport(path, jp_references={"local-case":REFERENCE})
            self.assertNotIn("case_binding", archive.read())
            with self.assertRaisesRegex(ValueError, "different"):
                BellExport(path, jp_references={"local-case":NUMBER+"|3"})
            feed["case_binding"] = ["local-case", notice_binding(NUMBER+"|3")]
            path.write_text(json.dumps(feed), encoding="utf-8")
            with self.assertRaises(ValueError):
                archive.read()
