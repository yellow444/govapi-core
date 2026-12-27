import unittest
from hashlib import sha256
from io import BytesIO
from unittest.mock import patch

from adapters.san_marino_land import (
    _entry, _verify_pdf, SanMarinoLandResolution, SubmissionStatusError, PATH, LIMIT, PDF_LIMIT,
)


SECTION = "<section><h4>Delibere di Espropriazione - Pubblicazione</h4><ul>{}</ul></section>"
ROW = ('<li><a href="/pub2/GovSM/dam/jcr:synthetic/resolution.pdf">'
       'Delibera del Congresso di Stato n.999 del 3 maggio 2099</a> (data di pubblicazione 14 giugno 2099)</li>')


class SanMarinoResolutionTests(unittest.TestCase):
    def test_publication_date_is_independent_of_the_resolution_date(self):
        for row in [ROW, ROW.replace("3 maggio 2099", "3/5/99").replace("14 giugno 2099", "14/6/2099")]:
            with self.subTest(row=row):
                self.assertEqual(_entry(SECTION.format(row).encode(), "999", "2099-05-03"),
                                 ("2099-06-14", "/pub2/GovSM/dam/jcr:synthetic/resolution.pdf"))

    def test_duplicate_wrong_agency_external_file_and_missing_date_fail(self):
        for row in [ROW * 2, ROW.replace("3 maggio", "4 maggio"),
                    ROW.replace("Congresso di Stato", "CPT"),
                    ROW.replace("/pub2/", "https://invalid.example/pub2/"),
                    ROW.replace("14 giugno 2099", "31 giugno 2099")]:
            with self.subTest(row=row), self.assertRaises(SubmissionStatusError):
                _entry(SECTION.format(row).encode(), "999", "2099-05-03")
        with self.assertRaises(SubmissionStatusError):
            _entry(SECTION.replace("Espropriazione", "Altro").format(ROW).encode(), "999", "2099-05-03")

    @patch("adapters.san_marino_land._download")
    def test_pdf_contents_and_replacement_at_same_path(self, download):
        from pypdf import PdfWriter
        from pypdf.generic import DecodedStreamObject, NameObject

        reader = SanMarinoLandResolution()
        hashes = []
        for size in (10, 20):
            writer = PdfWriter()
            page = writer.add_blank_page(width=100, height=100)
            stream = DecodedStreamObject()
            stream.set_data(f"0 0 {size} {size} re f".encode())
            page[NameObject("/Contents")] = writer._add_object(stream)
            data = BytesIO()
            writer.write(data)
            raw = data.getvalue()
            download.side_effect = [SECTION.format(ROW).encode(), raw]
            result = reader.status("2099-05-03|999")
            download.assert_any_call(PATH, "text/html", LIMIT)
            download.assert_called_with("/pub2/GovSM/dam/jcr:synthetic/resolution.pdf", "application/pdf", PDF_LIMIT)
            self.assertEqual(result["pdf_pages"], 1)
            self.assertEqual(result["pdf_sha256"], sha256(raw).hexdigest())
            hashes.append(result["pdf_sha256"])
        self.assertNotEqual(*hashes)
        for invalid in (b"<html>", raw[:-10], b"%PDF-1.7\n%%EOF"):
            with self.assertRaises(SubmissionStatusError):
                _verify_pdf(invalid)
