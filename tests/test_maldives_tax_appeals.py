import unittest

from adapters.maldives_tax_appeals import _result, STATES, SubmissionStatusError


NUMBER = "TAT-CA-G/2099/999"
PDF = '<td><a href="https://www.tat.gov.mv/wp-content/uploads/2099/01/synthetic.pdf">Download</a></td>'


def register(section, download="", copies=1):
    extra = "<th>Download</th>" if section == "completed" else ""
    row = f"<tr><td>{NUMBER}</td><td>Example</td><td>Example</td><td>01/01/2099</td>{download}</tr>"
    return (f'<link rel="canonical" href="https://www.tat.gov.mv/en/status/{section}-en/">'
            f'<h1 class="page-title">{section.title()}</h1><table class="tat-table">'
            f'<tr><th>Number</th><th>Claimant</th><th>Respondent</th><th>Date</th>{extra}</tr>{row * copies}</table>')


class MaldivesAppealsTests(unittest.TestCase):
    def test_completed_requires_an_official_decision_file(self):
        self.assertEqual(_result(register("completed", PDF).encode(), "completed", NUMBER),
                         {"state": STATES["completed"], "events": []})
        for bad in [register("completed", "<td></td>"), register("completed", PDF.replace("www.tat.gov.mv", "invalid.example")),
                    register("completed", PDF, 2), register("completed", PDF).replace("</table>", ""),
                    register("completed", PDF).replace("class=\"tat-table\"", ""),
                    register("completed", PDF).replace("en/status/completed-en/", "en/status/ongoing-en/")]:
            with self.subTest(bad=bad), self.assertRaises(SubmissionStatusError):
                _result(bad.encode(), "completed", NUMBER)

    def test_ongoing_and_returned_make_only_the_named_register_claim(self):
        for section in ("ongoing", "returned"):
            with self.subTest(section=section):
                self.assertEqual(_result(register(section).encode(), section, NUMBER), {"state": STATES[section], "events": []})
                with self.assertRaises(SubmissionStatusError):
                    _result(register(section).encode(), section, NUMBER[:-1])
