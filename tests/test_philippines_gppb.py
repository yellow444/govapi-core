import unittest

from adapters.philippines_gppb import _result, SubmissionStatusError


HEADER = "<tr><td>NPM Number</td><td>Title</td><td>Requesting Agency</td><td>Remarks</td></tr>"
ROW = "<tr><td><a>NPM No. 000-2099</a></td><td>Sample question</td><td>Example agency</td><td>{}</td></tr>"


class PhilippinesOpinionsTests(unittest.TestCase):
    def test_only_the_board_label_is_returned(self):
        for remark, state in [
                ("Applicable", "Opinion marked applicable"),
                ("Not applicable – sample reason", "Opinion marked not applicable"),
                ("Applicable with reservations", "Opinion listed with remarks"),
                ("", "Opinion listed without an applicability remark")]:
            with self.subTest(remark=remark):
                page = "<table>" + HEADER + ROW.format(remark) + "</table>"
                self.assertEqual(_result(page.encode(), "000-2099"), {"state": state, "events": []})

    def test_exactly_one_opinion_in_a_labelled_table(self):
        row = ROW.format("Applicable")
        for body in [row, HEADER + row * 2, HEADER + row.replace("000-2099", "001-2099")]:
            with self.subTest(body=body), self.assertRaises(SubmissionStatusError):
                _result(("<table>" + body + "</table>").encode(), "000-2099")
