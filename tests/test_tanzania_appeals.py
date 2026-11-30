import hashlib
import unittest
from unittest.mock import patch

from adapters.submission_status import SubmissionStatusError
from adapters.tanzania_appeals import TanzaniaAppeal


class TanzaniaAppealsTest(unittest.TestCase):
    def test_edition_full_case_and_document_must_agree(self):
        pdf = b"%PDF-synthetic PPAA fixture"
        digest = hashlib.sha256(pdf).hexdigest()
        selection = f"2040-2041|321/2039-2040|{digest}"
        headers = "".join(f"<th>{s}</th>" for s in ("#", "Kesi Namba", "Mlalamikaji", "Mlalamikiwa", "Pakua"))
        address = "https://www.ppaa.go.tz/uploads/appeals/123/synthetic.pdf"
        row = f'<tr><th>1</th><td>APPEAL CASE NO. 321 OF 2039-40</td><td>A</td><td>B</td><td><a href="{address}">Download</a></td></tr>'
        def page(rows):
            return f"<html><h4>2040-2041</h4><table><tr>{headers}</tr>{rows}</table></html>".encode()

        service = TanzaniaAppeal()
        with patch("adapters.tanzania_appeals.fetch", side_effect=[page(row), pdf]):
            self.assertEqual(service.status(selection)["state"], "Appeal decision listed in PPAA register")
        for source, document in (
                (page(row + row), pdf), (page(row.replace("2039-40", "2040-41")), pdf),
                (page(row.replace("www.ppaa.go.tz", "example.org")), pdf),
                (page(row).replace(b"<h4>2040-2041", b"<h4>2039-2040"), pdf),
                (page(row), b"%PDF-replacement")):
            with self.subTest(), patch("adapters.tanzania_appeals.fetch", side_effect=[source, document]):
                with self.assertRaises(SubmissionStatusError):
                    service.status(selection)
