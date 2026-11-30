import unittest
from unittest.mock import patch

from adapters.submission_status import SubmissionStatusError
from adapters.trinidad_clearance import TrinidadClearance, read_case
from public_case_watch import PUBLIC_LABELS


class ClearanceTests(unittest.TestCase):
    row = "900001"
    number = "0099001/2090"

    def field(self, key, value):
        return f'<div id="cec_applications___{key}_ro" class="fabrikElementReadOnly">{value}</div>'

    def page(self, status, *, row=None, number=None, extra=""):
        content = "".join((self.field("id", row or self.row), self.field("cecnum", number or self.number),
                           self.field("status", status), self.field("receipt_date", "01-Jan-2080"),
                           self.field("applicant", "Fictional private name"), extra))
        return (f'<div id="details_1_{self.row}" class="fabrikForm fabrikDetails"><div>{content}</div></div>').encode()

    def test_dated_milestones_and_public_fields(self):
        for text, expected in (("CEC ISSUED   5-Nov-2091", "CEC issued"),
                               ("Ack/RFI Letter: 5-November-2091", "Ack/RFI letter recorded"),
                               ("Clarification Letter<br>5 Nov 2091", "Clarification letter recorded")):
            with self.subTest(status=expected):
                result = read_case(self.page(text), self.row, self.number)
                self.assertIn(result["state"], PUBLIC_LABELS["tt"])
                self.assertEqual(result, {"state": expected, "status_date": "2091-11-05", "events": [],
                                          "source": "Environmental Management Authority of Trinidad and Tobago"})

    def test_refuse_wrong_case_ambiguous_field_or_unrecognized_status(self):
        issued = "CEC ISSUED 5-Nov-2091"
        cases = (self.page(issued, row="900002"), self.page(issued, number="99001/2090"),
                 self.page(issued).replace(b'details_1_900001', b'details_1_900002'),
                 self.page(issued, extra=self.field("status", issued)), self.page(issued) * 2,
                 self.page("CEC ISSUED"), self.page("CEC ISSUED 31-Feb-2091"), self.page("OTHER 5-Nov-2091"),
                 self.page(issued + " · Clarification Letter 5-Nov-2091"), self.page(issued)[:-6])
        for i, page in enumerate(cases):
            with self.subTest(case=i), self.assertRaises(SubmissionStatusError):
                read_case(page, self.row, self.number)

    def test_reference_cannot_set_host_path_or_query(self):
        with patch("adapters.trinidad_clearance.fetch_case") as fetch:
            for value in ("https://other.example/", "../1|001/2090", "1|001/2090?a=b", "001/2090"):
                with self.subTest(value=value), self.assertRaises(ValueError):
                    TrinidadClearance().status(value)
            fetch.assert_not_called()
