import unittest
from unittest.mock import patch

from adapters.jamaica_gojep import JamaicaContractAward, SubmissionStatusError, _result


class JamaicaAwardTests(unittest.TestCase):
    def setUp(self):
        self.lines = ["Contract Award Notice", "Tender Reference Number:", "SAMPLE/TENDER",
                      "Contract award date", "Date: 12/03/2025 (dd/mm/yyyy)",
                      "Commencement date", "Date: 20/03/2025 (dd/mm/yyyy)",
                      "DATE OF DISPATCH OF THIS NOTICE:", "15/03/2025 (dd/mm/yyyy)"]

    def test_only_the_ordered_tender_and_award_date_are_returned(self):
        self.assertEqual(_result(self.lines, "SAMPLE/TENDER"),
                         {"state": "Contract award notice published", "decision_date": "2025-03-12", "events": []})
        for lines, ref in [(self.lines, "SAMPLE/TEN"), (self.lines + self.lines, "SAMPLE/TENDER"),
                           (self.lines[:4] + self.lines[5:], "SAMPLE/TENDER"),
                           (self.lines[:4] + ["Date: 31/02/2025 (dd/mm/yyyy)"], "SAMPLE/TENDER")]:
            with self.subTest(lines=lines, ref=ref), self.assertRaises(SubmissionStatusError):
                _result(lines, ref)

    @patch("adapters.jamaica_gojep.HTTPSConnection")
    def test_malformed_reference_never_opens_a_connection(self, connection):
        with self.assertRaises(ValueError):
            JamaicaContractAward().status("https://invalid.example/not-a-notice")
        connection.assert_not_called()
