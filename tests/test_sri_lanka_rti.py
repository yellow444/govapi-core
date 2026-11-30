import unittest

from adapters.sri_lanka_rti import _order_path, _result, SubmissionStatusError


PATH = "/web/images/pdf/RTI2099/example-order.pdf"
ARTICLE = ('<h2 itemprop="headline">Example request (RTI NO.999/2099)</h2>'
           f'<div itemprop="articleBody"><p><a href="{PATH}">Order</a></p></div>')
ORDER = "RTIC App/No : 999/2099 Heard on : 01.01.2099 Decided on : 03.02.2099"


class SriLankaOrderTests(unittest.TestCase):
    def test_correct_case_and_decision_date(self):
        self.assertEqual(_order_path(ARTICLE.encode(), "999/2099"), PATH)
        self.assertEqual(_result(ORDER, "999/2099"),
                         {"state": "RTI Commission order published", "decision_date": "2099-02-03", "events": []})

    def test_article_and_document_must_both_match(self):
        for article in [ARTICLE.replace("999/2099", "998/2099"),
                        ARTICLE.replace(PATH, "https://invalid.example" + PATH),
                        ARTICLE.replace("articleBody", "unrelated"), ARTICLE.replace("Order</a>", f'Order</a><a href="{PATH}">Copy</a>')]:
            with self.subTest(article=article), self.assertRaises(SubmissionStatusError):
                _order_path(article.encode(), "999/2099")
        for text in [ORDER.replace("999/2099", "998/2099"), ORDER.replace("Decided on", "Received on"),
                     ORDER.replace("03.02", "31.02"), ORDER + " Decided on : 05.04.2099"]:
            with self.subTest(text=text), self.assertRaises(SubmissionStatusError):
                _result(text, "999/2099")
