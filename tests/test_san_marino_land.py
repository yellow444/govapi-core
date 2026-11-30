import unittest

from adapters.san_marino_land import _result, SubmissionStatusError


SECTION = "<section><h4>Delibere di Espropriazione - Pubblicazione</h4><ul>{}</ul></section>"
ROW = ('<li><a href="/pub2/GovSM/dam/jcr:synthetic/resolution.pdf">'
       'Delibera del Congresso di Stato n.999 del 3 maggio 2099</a> (data di pubblicazione 14 giugno 2099)</li>')


class SanMarinoResolutionTests(unittest.TestCase):
    def test_publication_date_is_independent_of_the_resolution_date(self):
        for row in [ROW, ROW.replace("3 maggio 2099", "3/5/99").replace("14 giugno 2099", "14/6/2099")]:
            with self.subTest(row=row):
                self.assertEqual(_result(SECTION.format(row).encode(), "999", "2099-05-03"),
                                 {"state": "State Congress resolution listed in land-acquisition register",
                                  "publication_date": "2099-06-14", "events": []})

    def test_duplicate_wrong_agency_external_file_and_missing_date_fail(self):
        for row in [ROW * 2, ROW.replace("3 maggio", "4 maggio"),
                    ROW.replace("Congresso di Stato", "CPT"),
                    ROW.replace("/pub2/", "https://invalid.example/pub2/"),
                    ROW.replace("14 giugno 2099", "31 giugno 2099")]:
            with self.subTest(row=row), self.assertRaises(SubmissionStatusError):
                _result(SECTION.format(row).encode(), "999", "2099-05-03")
        with self.assertRaises(SubmissionStatusError):
            _result(SECTION.replace("Espropriazione", "Altro").format(ROW).encode(), "999", "2099-05-03")
