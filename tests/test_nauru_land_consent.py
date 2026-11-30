from unittest import TestCase
from unittest.mock import patch

from adapters.nauru_land_consent import NauruLandConsent, find_consent, selector
from adapters.submission_status import SubmissionStatusError


ISSUE = "77/2022"
REFERENCE = "1/2022"
HEADER = "GOVERNMENT GAZETTE PUBLISHED BY AUTHORITY ----- No. 77 25th March, 2022 Nauru"
NOTICE = (
    "G.N.No. 5/2022 LAND TRANSFER As according to Cabinet Submission No. 1/2022 – "
    "consent for Transfer of Land Ownership between Example A and Example B was considered "
    "and approval has been granted on Thursday, 24th March 2022 for the transfer. PRESIDENT"
)


class NauruLandConsentTests(TestCase):
    def test_returns_selected_page_and_dates(self):
        second = NOTICE.replace("No. 1/2022", "No. 2/2022").replace("24th March", "23rd March")
        with patch("adapters.nauru_land_consent.read_decision_pages", return_value=[HEADER, NOTICE, second]):
            first = NauruLandConsent().status(f"{ISSUE}|{REFERENCE}")
            next_case = NauruLandConsent().status(f"{ISSUE}|2/2022")
        self.assertEqual(first["decision_date"], "2022-03-24")
        self.assertEqual(first["publication_date"], "2022-03-25")
        self.assertTrue(first["source_url"].endswith("#page=2"))
        self.assertEqual(first["events"], [])
        self.assertNotIn(REFERENCE, str(first))
        self.assertEqual(next_case["decision_date"], "2022-03-23")
        self.assertTrue(next_case["source_url"].endswith("#page=3"))

    def test_rejects_missing_or_ambiguous_decisions(self):
        for pages in (
            [HEADER.replace("No. 77", "No. 78"), NOTICE, ""],
            [HEADER, NOTICE, NOTICE],
            [HEADER, NOTICE.replace("No. 1/2022", "No. 11/2022"), ""],
            [HEADER, NOTICE.replace("PRESIDENT", ""), ""],
            [HEADER, NOTICE.replace("24th March", "26th March"), ""],
            [HEADER, NOTICE.replace("approval has been granted", "approval has been denied"), ""],
        ):
            with self.subTest(pages=pages), self.assertRaises(SubmissionStatusError):
                find_consent(pages, ISSUE, REFERENCE)

    def test_disallows_other_issues_and_paths(self):
        for value in ("../77/2022|1/2022", "77/2022|0/2022", "77/2022|1/2022|extra", "78/2022|1/2022"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                selector(value)
