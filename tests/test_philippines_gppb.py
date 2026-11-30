import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from adapters.philippines_gppb import PhilippinesProcurementOpinion, _live_document, _result, SubmissionStatusError


HEADER = "<tr><td>NPM Number</td><td>Title</td><td>Requesting Agency</td><td>Remarks</td></tr>"
ROW = "<tr><td><a>NPM No. 000-2099</a></td><td>Sample question</td><td>Example agency</td><td>{}</td></tr>"
DOCUMENT = '<html><head><link rel="canonical" href="https://www.gppb.gov.ph/non-policy-matter/"></head>{}</html>'


class PhilippinesOpinionsTests(unittest.TestCase):
    def test_only_the_board_label_is_returned(self):
        for remark, state in [
                ("Applicable", "Opinion marked applicable"),
                ("Not applicable – sample reason", "Opinion marked not applicable"),
                ("Applicable with reservations", "Opinion listed with remarks"),
                ("", "Opinion listed without an applicability remark")]:
            with self.subTest(remark=remark):
                page = "<table>" + HEADER + ROW.format(remark) + "</table>"
                self.assertEqual(_result(DOCUMENT.format(page).encode(), "000-2099"), {"state": state, "events": []})

    def test_exactly_one_opinion_in_a_labelled_table(self):
        row = ROW.format("Applicable")
        for body in [row, HEADER + row * 2, HEADER + row.replace("000-2099", "001-2099")]:
            with self.subTest(body=body), self.assertRaises(SubmissionStatusError):
                _result(DOCUMENT.format("<table>" + body + "</table>").encode(), "000-2099")

    def test_stop_after_the_html_closes_across_two_network_chunks(self):
        response = Mock()
        response.read1.side_effect = [b"<html><body></body></ht", b"ml>\n<!-- cache footer -->", TimeoutError()]
        self.assertTrue(_live_document(response).startswith(b"<html>"))
        self.assertEqual(response.read1.call_count, 2)

    def test_explicit_snapshot_preserves_retrieval_date_and_rejects_partial_or_uncanonical_html(self):
        page = DOCUMENT.format("<table>" + HEADER + ROW.format("Applicable") + "</table>")
        with TemporaryDirectory() as directory:
            path = Path(directory) / "gppb-2025-01-12.html"
            with (patch.dict("os.environ", {"GOVAPI_PH_GPPB_SNAPSHOT": str(path)}),
                  patch("adapters.philippines_gppb.HTTPSConnection") as connection):
                path.write_text(page, encoding="utf-8")
                result = PhilippinesProcurementOpinion().status("000-2099")
                self.assertEqual(result["source"], "GPPB operator-saved register")
                self.assertEqual(result["retrieved_on"], "2025-01-12")
                for bad in [page.replace("</html>", ""), page.replace("www.gppb.gov.ph", "invalid.example")]:
                    path.write_text(bad, encoding="utf-8")
                    with self.assertRaises(SubmissionStatusError):
                        PhilippinesProcurementOpinion().status("000-2099")
                connection.assert_not_called()
