from unittest import TestCase
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from adapters.bosnia_award import BosnianAwardNotice
from adapters.public_cases import EXAMPLE
from adapters.submission_status import SubmissionStatusError


class AwardNoticeTests(TestCase):
    def setUp(self):
        self.reader = BosnianAwardNotice()
        self.row = {"Id": 27, "Number": "1-2-3-4/20", "Announced": "2020-08-02T01:00:00+02:00"}

    def test_converts_publication_to_utc_and_omits_identifiers(self):
        with patch("adapters.bosnia_award.public_json", return_value={"value": [self.row]}) as read:
            for ref in ("27", self.row["Number"], EXAMPLE):
                with self.subTest(ref=ref):
                    self.assertEqual(self.reader.status(ref),
                                     {"state": "Award notice published", "publication_date": "2020-08-01", "events": []})
                    host, path = read.call_args.args
                    self.assertEqual((host, urlsplit(path).path), ("open.ejn.gov.ba", "/AwardNoticesBase"))
                    query = parse_qs(urlsplit(path).query)
                    if ref == EXAMPLE:
                        self.assertEqual(query["$top"], ["1"])
                    else:
                        self.assertIn(ref, query["$filter"][0])

    def test_rejects_ambiguous_unmatched_and_undated_notices(self):
        for response in ({"value": []}, {"value": [self.row, self.row]}, {"value": [dict(self.row, Id=28)]},
                         {"value": [dict(self.row, Announced="2020-08-01")]},
                         {"value": [self.row], "@odata.nextLink": "/more"}):
            with self.subTest(response=response), patch("adapters.bosnia_award.public_json", return_value=response):
                with self.assertRaises(SubmissionStatusError):
                    self.reader.status("27")
        with patch("adapters.bosnia_award.public_json") as read:
            with self.assertRaises(ValueError):
                self.reader.status("27 or Id gt 0")
            read.assert_not_called()
