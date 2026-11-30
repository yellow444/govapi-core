import unittest

from adapters.saint_lucia_fsra import ARTICLE, IMAGE_PATH, binding, image_sources, match_cells, selector
from adapters.submission_status import SubmissionStatusError


class FsraTests(unittest.TestCase):
    reference = "6|Example Mutual Co.|general"
    cells = ("6", "Example Mutual Co.", "General", "Under Judicial Management – Example Manager")

    def test_same_row_company_business_class_and_annotation(self):
        match_cells(self.cells, *selector(self.reference))
        for i, change in enumerate(("7", "Other Mutual Co.", "Long-term", "Company representative")):
            cells = list(self.cells)
            cells[i] = change
            with self.subTest(), self.assertRaises(SubmissionStatusError):
                match_cells(cells, *selector(self.reference))
        self.assertNotEqual(binding(self.reference), binding(self.reference.replace("6|", "7|")))
        with self.assertRaises(SubmissionStatusError):
            match_cells((*self.cells[:3], "Under Judicial Management review pending"), *selector(self.reference))
        with self.assertRaises(ValueError):
            selector(self.reference.replace("6|", "06|"))

    def test_edition_and_original_sheet_order(self):
        marker = '<p><img src="data:image/png;base64,eA=="></p>'
        body = (f'<article class="item-page"><h2>Insurance Companies - Regulated Entities</h2>'
                f'<div itemprop="articleBody"><p>{ARTICLE}</p>{marker}'
                f'<p><img src="{IMAGE_PATH}21.png"></p><p><img src="{IMAGE_PATH}31.png"></p></div></article>')
        self.assertEqual(len(image_sources(body)), 3)
        for changed in (body+body, body.replace(marker, marker+marker), body.replace("2025.", "2026."),
                        body.replace(IMAGE_PATH+"31.png", IMAGE_PATH+"21.png")):
            with self.subTest(), self.assertRaises(SubmissionStatusError):
                image_sources(changed)
