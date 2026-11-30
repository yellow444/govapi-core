from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from adapters.ghana_award import GhanaAwardNotice, award_binding, read_notice
from adapters.submission_status import SubmissionStatusError
from public_case_watch import GHANA_AWARD, status_code
from serve import BellExport


FIELDS = ("FICTIONAL/TENDER/TEST", "Example Authority", "Synthetic typewriters", "Imaginary Supplier")
LETTER = """The Government of the Republic of Ghana
Example Authority
Date 09/05/2099
In reply please quote
FICTIONAL/TENDER/TEST
Example Authority
_____
RE: Synthetic typewriters
SUB: NOTIFICATION OF CONTRACT AWARD
1. Reference is being made to the bid documents submitted by 06/05/2099 , for the above captioned matter.
2. Kindly be informed that the Example Authority Head of Entity on 08/05/2099 , approved award of the contract to
Imaginary Supplier For Synthetic typewriters at the contract price of GHS 99.00 VAT inclusive.
CONGRATULATIONS
_____
"""


class GhanaContractAwardTests(unittest.TestCase):
    def test_reads_only_the_award_clause_date(self):
        result = read_notice(LETTER, *FIELDS)
        self.assertEqual(result["state"], GHANA_AWARD)
        self.assertEqual(result["decision_date"], "2099-05-08")
        self.assertEqual(result["events"], [])
        self.assertFalse(any(value in str(result) for value in FIELDS))

    def test_other_tenders_suppliers_and_notice_types_fail(self):
        for key in range(4):
            values = list(FIELDS)
            values[key] += " extended"
            with self.subTest(field=key), self.assertRaises(SubmissionStatusError):
                read_notice(LETTER, *values)
        for original, replacement in [
            ("approved award", "recommended award"), ("contract to", "contract for"), ("GHS 99", "GHS 0"),
            ("08/05/2099", "18/05/2099"), ("06/05/2099", "31/02/2099"), ("GHS", "USD"),
            ("CONGRATULATIONS", "subject to a condition"), ("CONGRATULATIONS", "CONGRATULATIONS cancelled"),
            ("NOTIFICATION OF CONTRACT AWARD", "INVITATION TO TENDER")
        ]:
            with self.subTest(original=original), self.assertRaises(SubmissionStatusError):
                read_notice(LETTER.replace(original, replacement), *FIELDS)

    def test_download_is_bound_to_the_fixed_official_notice_and_digest(self):
        digest = sha256(b"%PDF-original").hexdigest()
        selection = "|".join(["999999901/999999902", digest, *FIELDS])
        with patch("adapters.ghana_award.download_decision_pdf", return_value=b"%PDF-other") as request:
            with self.assertRaises(SubmissionStatusError):
                GhanaAwardNotice().status(selection)
            request.assert_called_once_with("www.ghaneps.gov.gh",
                "/epps/cft/downloadNotice.do?resourceId=999999901&lang=en&documentId=999999902&noticeType=430", "GHANEPS")
            with self.assertRaises(ValueError):
                GhanaAwardNotice().status(selection.replace("999999901/999999902", "https://example.invalid/path"))
            self.assertEqual(request.call_count, 1)

    def test_archive_requires_the_original_alias_and_selection(self):
        reference = "|".join(["999999901/999999902", "a" * 64, *FIELDS])
        alias = "my-award"
        feed = {"schema": 1, "country": "gh", "organization": "local-team", "environment": "prod",
                "case_binding": [alias, award_binding(reference)],
                "items": [{"id": f"watch:{alias}:{status_code(GHANA_AWARD)}", "subject": f"{alias} · {GHANA_AWARD}",
                           "received_at": "2099-08-12T12:35:00+00:00"}]}
        with TemporaryDirectory() as directory:
            file = Path(directory, "feed.json")
            file.write_text(json.dumps(feed), encoding="utf-8")
            def open_archive(reference):
                return BellExport(file, gh_provider=(None, None, None, {alias: reference}))
            self.assertEqual(open_archive(reference).country, "gh")
            for changed in [reference + " X", reference.replace("a"*64, "b"*64)]:
                with self.assertRaises(ValueError):
                    open_archive(changed)
            with self.assertRaises(ValueError):
                BellExport(file)
