from importlib.util import find_spec
from unittest import TestCase, skipUnless
from unittest.mock import Mock, patch

from adapters.dominica_subdivision import FIRST_COLUMNS, STATES, decision, find_decision, selector
from adapters.submission_status import SubmissionStatusError


DISTRICT = "10"
REF = "10/000/00-EX"
NAME = "Example Owner Ltd"
LOCATION = "EXAMPLE ESTATE"


def register(rows, district=DISTRICT):
    title = f"District {district} Approved Subdivisions"
    page = Mock()
    page.extract_text.return_value = title
    page.extract_tables.return_value = [[[title], FIRST_COLUMNS, *rows]]
    return page


class SubdivisionDecisionTests(TestCase):
    def test_reads_printed_precision_and_label(self):
        self.assertEqual(decision("Approved 8/12/2005"), {"state": STATES["Approved"],
                         "decision_date_printed": "8/12/2005", "decision_date": "2005-12-08"})
        self.assertEqual(decision("Withdrawn-17/05/89"), {"state": STATES["Withdrawn"], "decision_date_printed": "17/05/89"})
        self.assertEqual(decision("Disapproved-07/06/97"), {"state": STATES["Disapproved"], "decision_date_printed": "07/06/97"})
        self.assertEqual(decision("Approved 2001"), {"state": STATES["Approved"], "decision_date_printed": "2001"})
        self.assertEqual(decision("Pending"), {"state": STATES["Pending"]})
        for value in ("", "Approved pending review", "Approved 31/02/2003", "Pending 1/1/2001",
                      "Not approved", "Approved 1/2-2001"):
            with self.assertRaises(SubmissionStatusError):
                decision(value)

    def test_paths_and_other_districts_are_unselectable(self):
        self.assertEqual(selector(f"{DISTRICT}|{REF}|{NAME}|{LOCATION}"), (DISTRICT, REF, NAME, LOCATION))
        for value in (f"../10|{REF}|{NAME}|{LOCATION}", f"20|{REF}|{NAME}|{LOCATION}", f"10|{REF}||{LOCATION}"):
            with self.assertRaises(ValueError):
                selector(value)

    @skipUnless(find_spec("pdfplumber"), "PDF support is optional")
    def test_requires_matching_header_and_one_row_across_all_pages(self):
        row = [NAME, REF, LOCATION, "Disapproved-07/06/97"]
        second = ["Another applicant", "10/001/00-EX", LOCATION, "Approved 07/06/1997"]
        with patch("pdfplumber.open") as opened:
            doc = opened.return_value.__enter__.return_value
            doc.pages = [register([row, second])]
            result = find_decision(b"%PDF-test", DISTRICT, REF, NAME, LOCATION)
            self.assertEqual(result["state"], STATES["Disapproved"])
            self.assertNotIn("decision_date", result)
            for pages in ([register([row]), register([row])], [register([row], "20")],
                          [register([[NAME, REF, "OTHER", "Approved"]])], [register([second])],
                          [register([["Other person", REF, LOCATION, "Approved"]])],
                          [register([[NAME, REF, LOCATION, ""]])]):
                doc.pages = pages
                with self.assertRaises(SubmissionStatusError):
                    find_decision(b"%PDF-test", DISTRICT, REF, NAME, LOCATION)
