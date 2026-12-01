import unittest
from unittest.mock import patch

from adapters.kiribati_award import COLUMNS, HEADING, ProcurementAward, read_award, selector
from adapters.submission_status import SubmissionStatusError
from public_case_watch import KI_AWARD


REFERENCE = "101|EX-DEMO-24|Demo office|Training hall roof|Example Ltd"
INVITATION = """<title>EX-DEMO-24 | Central Procurement Unit</title><article class="node--type-tenders">
<div class="field--name-body">Demo office</div>
<div class="field--name-field-description"><div class="field__item">Training hall roof</div></div>
<div class="field--name-field-oop"><time datetime="2024-01-03T00:00:00Z"/></div>
<div class="field--name-field-closing-date"><time datetime="2024-02-01T00:00:00Z"/></div></article>"""
ROW = ("Demo office", "Training hall roof", "Example Ltd", "$12,345.50")


def register(rows):
    cells = []
    for i, name in enumerate(COLUMNS):
        data = "".join("<p>" + row[i] + "</p>" for row in rows) if i < 4 else ""
        cells.append("<td><p>" + name + "</p>" + data + "</td>")
    return ('<title>Awarded Contracts | Central Procurement Unit</title><article class="node--type-page">'
            '<table><tbody><tr><td><h4>' + HEADING + '</h4><p>2024 Procurement</p></td></tr><tr>' +
            "".join(cells) + '</tr></tbody></table></article>')


class KiribatiMediumValueAwardTests(unittest.TestCase):
    def test_matched_documents(self):
        with patch("adapters.kiribati_award.read_page", side_effect=[INVITATION, register([ROW])]) as fetch:
            result = ProcurementAward().status(REFERENCE)
        self.assertEqual(fetch.call_args_list[0].args, ("/-101",))
        self.assertEqual(fetch.call_args_list[1].args, ("/-189",))
        self.assertEqual(result["state"], KI_AWARD)
        self.assertEqual(result["approved_value_aud"], "12345.50")
        self.assertEqual(result["award_year"], "2024")
        self.assertEqual(result["events"], [])
        self.assertNotIn("decision_date", result)

    def test_crossed_or_ambiguous_documents(self):
        cases = [
            (INVITATION.replace("EX-DEMO-24", "EX-OTHER-24"), register([ROW])),
            (INVITATION.replace("2024-02", "2023-02"), register([ROW])),
            (INVITATION, register([ROW, ROW])),
            (INVITATION, register([(*ROW[:2], "Other Ltd", ROW[3])])),
            (INVITATION, register([ROW]).replace("2024 Procurement", "2023 Procurement")),
            (INVITATION, register([ROW]).replace("Medium Value", "High Value")),
            (INVITATION, register([ROW]).replace("<p>Example Ltd</p>", "")),
            (INVITATION, register([ROW]).replace("$12,345.50", "$1,23,45")),
            (INVITATION, register([ROW]).replace("$12,345.50", "$75,000")),
        ]
        for i, (notice, listing) in enumerate(cases):
            with self.subTest(case=i), self.assertRaises(SubmissionStatusError):
                read_award(notice, listing, REFERENCE)

    def test_selector_rejects_urls_and_other_editions(self):
        for value in (REFERENCE.replace("101", "https://example.test/"), REFERENCE.replace("-24", "-25"), REFERENCE + "|extra"):
            with self.assertRaises(ValueError):
                selector(value)
