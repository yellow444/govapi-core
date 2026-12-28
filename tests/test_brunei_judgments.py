from hashlib import sha256
from io import BytesIO
from unittest import TestCase
from unittest.mock import patch

from adapters.brunei_judgments import BruneiAppealJudgment, JudgmentPage
from adapters.submission_status import SubmissionStatusError


class BruneiJudgmentTests(TestCase):
    def page(self, html, article_id=1):
        parser = JudgmentPage(article_id)
        parser.feed(html)
        parser.close()
        return parser

    def test_uses_court_date_in_the_matched_article(self):
        article = (
            '<article id="post-1"><p>Published: 3 Apr 2023</p>'
            '<h6>Date of Judgment: <span>1 Apr 2023</span></h6>'
            '<a href="https://www.judiciary.gov.bn/wp-content/uploads/sample.pdf">PDF</a></article>'
        )
        self.assertEqual(self.page(article).decision_date(), "2023-04-01")
        for invalid in (article + article, article.replace("post-1", "post-2"),
                        article.replace("www.judiciary.gov.bn", "example.com"),
                        article.replace("1 Apr", "31 Feb")):
            with self.subTest(invalid=invalid), self.assertRaises(SubmissionStatusError):
                self.page(invalid).decision_date()

    def test_requires_the_configured_slug_and_court(self):
        category = [{"id": 9, "slug": "court-of-appeal-bn"}]
        post = {"id": 1, "slug": "sample", "link": "https://www.judiciary.gov.bn/sample/",
                "type": "post", "status": "publish", "categories": [9]}
        for collection in ([], [post, post], [dict(post, slug="other")], [dict(post, categories=[1])],
                           [dict(post, link="https://example.com/sample/")]):
            with self.subTest(collection=collection), patch("adapters.brunei_judgments.public_json",
                                                           side_effect=[category, collection]):
                with self.assertRaises(SubmissionStatusError):
                    BruneiAppealJudgment().status("sample")

    def test_one_document_per_article(self):
        link = '<a href="https://www.judiciary.gov.bn/wp-content/uploads/sample.pdf">PDF</a>'
        article = '<article id="post-1"><h6>Date of Judgment: 1 Dec 2026</h6>{}</article>'
        self.assertEqual(self.page(article.format(link * 2)).pdf_paths, {"/wp-content/uploads/sample.pdf"})
        for invalid in (link + link.replace("sample", "other"), link.replace("sample", "../other")):
            with self.assertRaises(SubmissionStatusError):
                self.page(article.format(invalid)).decision_date()

    def test_checks_pdf_after_matching_the_article(self):
        from pypdf import PdfWriter
        from pypdf.generic import DecodedStreamObject, NameObject

        category = [{"id": 9, "slug": "court-of-appeal-bn"}]
        post = {"id": 1, "slug": "sample", "link": "https://www.judiciary.gov.bn/sample/",
                "type": "post", "status": "publish", "categories": [9]}
        html = (b'<article id="post-1"><h6>Date of Judgment: 1 Dec 2026</h6>'
                b'<a href="https://www.judiciary.gov.bn/wp-content/uploads/sample.pdf">PDF</a></article>')
        writer = PdfWriter()
        page = writer.add_blank_page(width=100, height=100)
        stream = DecodedStreamObject()
        stream.set_data(b"0 0 10 10 re f")
        page[NameObject("/Contents")] = writer._add_object(stream)
        data = BytesIO()
        writer.write(data)
        raw = data.getvalue()
        with patch("adapters.brunei_judgments.public_json", side_effect=[category, [post]] * 2), \
                patch("adapters.brunei_judgments._download", side_effect=[html, raw, html, b"<html>"]) as download:
            result = BruneiAppealJudgment().status("sample")
            self.assertEqual(result["pdf_pages"], 1)
            self.assertEqual(result["pdf_sha256"], sha256(raw).hexdigest())
            self.assertEqual(download.call_count, 2)
            with self.assertRaises(SubmissionStatusError):
                BruneiAppealJudgment().status("sample")
