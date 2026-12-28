import unittest
from unittest.mock import patch

from adapters.jamaica_gojep import (
    JamaicaContractAward, SubmissionStatusError, _find_notice, _result, LIST, PDF_LINK, PDF_SUFFIX,
)


class JamaicaAwardTests(unittest.TestCase):
    @patch("adapters.jamaica_gojep._download")
    def test_exact_row_on_second_page(self, download):
        notice = PDF_LINK + "11327315" + PDF_SUFFIX
        row = ('<tr><td><a href="/epps/cft/prepareViewCfTWS.do?resourceId=11121006">Title</a></td>'
               f'<td><a href="{notice.replace("&", "&amp;")}">PDF</a></td></tr>')
        download.side_effect = [
            b'<button id="nextNav" href="?d-16531-p=2"></button>',
            f'<table id="T01">{row.replace("11121006", "111210060")}{row}</table>'.encode(),
        ]
        self.assertEqual(_find_notice("11121006"), notice)
        download.assert_called_with(LIST + "?d-16531-p=2", "text/html")
        for invalid in (row + row, row.replace("lang=EN", "lang=FR"), row.replace("</td><td>", "</td></tr><tr><td>"),
                        row.replace(PDF_LINK, "https://example.org" + PDF_LINK)):
            download.side_effect = [f'<table id="T01">{invalid}</table>'.encode()]
            with self.assertRaises(SubmissionStatusError):
                _find_notice("11121006")

    @patch("adapters.jamaica_gojep._download")
    def test_pinned_pdf_skips_listing(self, download):
        download.return_value = b"invalid"
        with self.assertRaises(SubmissionStatusError):
            JamaicaContractAward().status("11327315|11121006")
        download.assert_called_once_with(PDF_LINK + "11327315" + PDF_SUFFIX, "application/pdf")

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
