from html import escape
import json
import unittest
from unittest.mock import patch

from adapters import india_cci as cci
from adapters.submission_status import SubmissionStatusError


NUMBER = "C-2099/01/12345"
FILE = "synthetic-order.pdf"
REFERENCE = NUMBER + "|" + FILE
PATH = "images/caseorders/en/" + FILE
HEADING = ("Page 1 of 3 COMPETITION COMMISSION OF INDIA Combination Registration No. " + NUMBER
           + " 1st January 2099 Notice under Section 6(2). Order under Section 31(1) of the Competition Act, 2002")
APPROVES = "Assessment complete. Therefore, the Commission approves the Proposed Combination under Section 31(1) of the Act."
DOCUMENT = {"title": "Section 31 Order", "file_name": PATH}


class IndiaCombinationTests(unittest.TestCase):
    def read(self, records=None, pages=(HEADING, APPROVES, ""), **updates):
        listed = {"combination_no": NUMBER, "order_status": "Approved", "decision_date": "01/01/2099",
                  "order_file_content": escape(json.dumps([DOCUMENT])), **updates}
        response = {"recordsFiltered": 1, "data": [listed]} if records is None else records
        with patch.object(cci, "HTTPSConnection") as connect, patch.object(cci, "read_decision_pages", return_value=pages) as read:
            wire = connect.return_value.getresponse.return_value.__enter__.return_value
            wire.status = 200
            wire.headers.get_content_type.return_value = "application/json"
            wire.read.return_value = json.dumps(response).encode()
            result = cci.IndiaCombinationApproval().status(REFERENCE)
            read.assert_called_once_with("www.cci.gov.in", "/" + PATH, "CCI", (0, -2, -1))
            return result

    def test_original_and_register_agree(self):
        self.assertEqual(self.read(), {"state": cci.CCI_APPROVAL, "decision_date": "2099-01-01",
                                       "source": cci.CCI_SOURCE, "events": []})

    def test_reject_missing_ambiguous_or_different_document(self):
        for args in ({"records": {"recordsFiltered": 2, "data": []}}, {"combination_no": NUMBER + "7"},
                     {"order_status": "Approved with modification"}, {"decision_date": "02/01/2099"},
                     {"order_file_content": json.dumps([DOCUMENT, DOCUMENT])},
                     {"order_file_content": json.dumps([{**DOCUMENT, "file_name": "images/caseorders/en/other.pdf"}])},
                     {"pages": (HEADING.replace(NUMBER, "C-2099/02/9876"), APPROVES, "")},
                     {"pages": (HEADING.replace("Section 31(1)", "Section 43A"), APPROVES, "")},
                     {"pages": (HEADING, "", "")}, {"pages": (HEADING, APPROVES, "Requoted. "+APPROVES)}):
            with self.subTest(args=args), self.assertRaises(SubmissionStatusError):
                self.read(**args)
        with self.assertRaises(ValueError):
            cci.IndiaCombinationApproval().status(NUMBER + "|https://example.org/other.pdf")
