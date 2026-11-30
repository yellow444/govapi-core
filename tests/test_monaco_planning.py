import unittest
from unittest.mock import patch

from adapters.monaco_planning import MonacoPlanningRuling, SubmissionStatusError, _result


REFERENCE = "2099/01-02-999999"
PAGE = f"""
<meta property="og:url" content="https://legimonaco.mc//jurisprudence/tribunal-supreme/{REFERENCE}">
<div class="infoValue" data-l10n="cases">Case law</div>
<div class="infoValue" data-l10n="juridiction_tribunal-supreme">Court</div>
<div class="infoBlock number"><i>IDBD</i><div class="infoValue">999999</div></div>
<div class="infoValue" data-l10n-date="2099-01-02">Date</div>
<span class="infoItem" data-l10n="thematic_immobilier_permis_de_construire">Topic</span>
<section class="casePart dispositif"><p>Example disposition</p></section>"""


class MonacoRulingTests(unittest.TestCase):
    def test_only_the_court_date_and_publication_state_are_returned(self):
        self.assertEqual(_result(PAGE.encode(), REFERENCE, "999999", "2099-01-02"),
                         {"state": "Building permit court decision published",
                          "decision_date": "2099-01-02", "events": []})

    def test_mismatched_metadata_and_another_subject_are_rejected(self):
        for old, new in [("https://legimonaco.mc/", "https://invalid.example/"),
                         (">999999<", ">999998<"), ('date="2099-01-02"', 'date="2099-01-03"'),
                         ("juridiction_tribunal-supreme", "juridiction_other"), ("casePart dispositif", "casePart visa"),
                         ("thematic_immobilier_permis_de_construire", "another_topic")]:
            with self.subTest(old=old), self.assertRaises(SubmissionStatusError):
                _result(PAGE.replace(old, new).encode(), REFERENCE, "999999", "2099-01-02")

    @patch("adapters.monaco_planning.HTTPSConnection")
    def test_invalid_calendar_date_is_rejected_before_network_access(self, connection):
        with self.assertRaises(ValueError):
            MonacoPlanningRuling().status("2099/02-30-999999")
        connection.assert_not_called()
