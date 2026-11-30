import unittest
from unittest.mock import patch
from xml.etree.ElementTree import Element, SubElement

from adapters import tonga_consumption_tax as ct


def report(fields, rows, keys=None):
    page = Element("page")
    for i, text in enumerate(fields):
        SubElement(page, "word", xMin=str(60 + 75 * i), yMin="100").text = text
    for row, y in zip(rows, keys or range(150, 150 + 20 * len(rows), 20)):
        for i, value in enumerate(row):
            for j, word in enumerate(value.split()):
                SubElement(page, "word", xMin=str(60 + 75 * i + j * 7), yMin=str(y)).text = word
    return [page]


class TongaConsumptionTaxTest(unittest.TestCase):
    number = "9876500"
    name = "Synthetic Company Ltd"

    def read(self, past, recent):
        old = report(ct.ARCHIVE_HEADER, past)
        new = report(ct.CURRENT_HEADER, recent)
        with (patch.object(ct, "EDITION_DIGEST", ct.sha256(b"%PDF-").hexdigest()),
              patch.object(ct, "current_path", return_value="/current.pdf"),
              patch.object(ct, "download_decision_pdf", return_value=b"%PDF-"),
              patch.object(ct, "pages", side_effect=[old, new])):
            return ct.TongaConsumptionTax().status(self.number + "|" + self.name)

    def test_matching_company_and_commencement_day(self):
        past = [[self.number, self.name, "Town", "Non Individual", "Company", "7/02/2024"]]
        result = self.read(past, [[self.number, self.name, "Island", "Village"]])
        self.assertEqual(result["ct_commencement_date"], "2024-02-07")
        self.assertEqual(result["classification_register_as_of"], "2025-05-27")
        self.assertEqual(result["events"], [])

    def test_mismatches_and_ambiguities(self):
        base = [self.number, self.name, "Town", "Non Individual", "Company", "7/02/2024"]
        row = [self.number, self.name, "Island", "Village"]
        for old, new in (([base], []), ([base], [row, row]), ([base, base], [row]),
                         ([base], [[self.number, "Other", "Island", "Village"]]),
                         ([[*base[:3], "Individual", *base[4:]]], [row]),
                         ([[*base[:4], "Partnership", base[5]]], [row]),
                         ([[*base[:5], "1/01/2026"]], [row])):
            with self.subTest(), self.assertRaises(ct.SubmissionStatusError):
                self.read(old, new)

    def test_replaced_historical_edition(self):
        with (patch.object(ct, "current_path", return_value="/current.pdf"),
              patch.object(ct, "download_decision_pdf", return_value=b"%PDF-different"),
              self.assertRaisesRegex(ct.SubmissionStatusError, "classified CT report differs")):
            ct.TongaConsumptionTax().status(self.number + "|" + self.name)

    def test_changed_headers_and_wrapped_cells(self):
        with patch.object(ct, "pages", return_value=report(("NOP", "Name", "Island", "Village"), [])):
            with self.assertRaises(ct.SubmissionStatusError):
                ct.selected_cells(b"", self.number, ct.CURRENT_HEADER)
        pages = report(ct.CURRENT_HEADER, [[self.number, self.name, "Town", "Village"]])
        SubElement(pages[0], "word", xMin="135", yMin="155").text = "Continuation"
        with patch.object(ct, "pages", return_value=pages), self.assertRaises(ct.SubmissionStatusError):
            ct.selected_cells(b"", self.number, ct.CURRENT_HEADER)

    def test_link_must_be_one_local_pdf(self):
        for link in ('<a href="https://other.invalid/a.pdf">CT Registration</a>',
                     '<a href="/sites/default/files/inline-files/../other.pdf">CT Registration</a>',
                     '<a href="/sites/default/files/inline-files/X.pdf">Other list</a>'):
            with (self.subTest(), patch.object(ct, "system_curl", return_value="curl"),
                  patch.object(ct, "fetch_official_html", return_value=link.encode()), self.assertRaises(ct.SubmissionStatusError)):
                ct.current_path()
