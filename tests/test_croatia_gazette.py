import unittest
from unittest.mock import patch

from adapters.croatia_gazette import CroatiaComplaint, ONT, parse
from adapters.submission_status import SubmissionStatusError
from public_case_watch import CROATIA_SOURCE, CROATIA_UPHELD


CASE = "U-III-7/2098"
ELI = "https://narodne-novine.nn.hr/eli/sluzbeni/2099/1/1"
TITLE = "Odluka Ustavnog suda Republike Hrvatske broj: " + CASE + " od 2. siječnja 2099."
FIRST_POINT = "I. Ustavna tužba se usvaja."


def metadata(prop, value, *, lang="", attr="content"):
    return f'<meta about="{ELI}{lang}" property="{ONT}{prop}" {attr}="{value}">'


def original():
    tags = [
        metadata("date_document", "2099-01-02"), metadata("date_publication", "2099-01-12"),
        metadata("title", TITLE, lang="/hrv"),
        metadata("type_document", "https://narodne-novine.nn.hr/resource/authority/document-type/ODLUKA", attr="resource"),
    ]
    text = ["Ustavni sud Republike Hrvatske", "ODLUKU", FIRST_POINT,
            "Obrazloženje", "Synthetic private paragraph", "Broj: " + CASE]
    return ("<html><head>" + "".join(tags) + "</head><body>"
            '<div class="articleDetails"><div class="title"><h2>' + TITLE + "</h2></div></div>"
            '<div class="article-column">' + "".join("<p>" + p + "</p>" for p in text) + "</div></body></html>")


class CroatianGazetteTests(unittest.TestCase):
    def test_matches_court_file_both_dates_and_primary_ruling(self):
        with patch("adapters.croatia_gazette.download", return_value=original()) as call:
            self.assertEqual(CroatiaComplaint().status(CASE + "|2099/1/1"), {
                "state": CROATIA_UPHELD, "source": CROATIA_SOURCE, "decision_date": "2099-01-02",
                "publication_date": "2099-01-12", "events": []})
            call.assert_called_once_with("2099", "1", "1")

    def test_rejects_a_partial_or_quoted_ruling_or_another_identity(self):
        html = original()
        for original_text, replacement in [
            ("Broj: " + CASE, "Broj: U-III-9/2098"),
            (f"<h2>{TITLE}", "<h2>Unrelated case"),
            (FIRST_POINT, FIRST_POINT.replace("usvaja.", "usvaja u dijelu.")),
            (FIRST_POINT, "Obrazloženje</p><p>" + FIRST_POINT),
            ("2099-01-12", "2099-02-31"),
            ("2099-01-12", "2099-01-01"),
            (metadata("date_document", "2099-01-02"), metadata("date_document", "2099-01-02") * 2),
            (ELI, ELI + "0"),
        ]:
            with self.subTest(replacement=replacement), self.assertRaises(SubmissionStatusError):
                parse(html.replace(original_text, replacement), CASE, ELI)

    def test_rejects_arbitrary_location_before_fetch(self):
        with patch("adapters.croatia_gazette.download") as fetch:
            with self.assertRaises(ValueError):
                CroatiaComplaint().status(CASE + "|https://example.invalid/path")
            fetch.assert_not_called()
