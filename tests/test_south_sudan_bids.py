import unittest
from unittest.mock import patch

from adapters.south_sudan_contract import HOST, bid_status, submission_deadline


class TenderTests(unittest.TestCase):
    def setUp(self):
        base = f"https://{HOST}"
        card = "/bid/492/example"
        pdf = "/sites/default/files/2026-12/tender.pdf"

        def page(path, body=""):
            return f'<link rel="canonical" href="{base}{path}">{body}'.encode()

        self.pages = {
            base + "/current-bids": page("/current-bids"),
            base + "/closed-bids": page("/closed-bids", f'<a class="card-to" href="{card}">'
                                        '<div class="when"><time>Friday, December 18, 2026 - 02:00</time></div></a>'),
            base + card: page(card, '<small>BID NUMBER: SS-123</small><div class="cat-wrap">'
                              '<span><small>Type:</small> Goods</span>'
                              '<span><small>Method:</small> National Competitive Bidding</span></div>'
                              '<div class="when"><small>Procuring Entity</small><h4>Women’s Project</h4></div>'
                              '<div class="when">'
                              '<small class="badge">Submission Deadline</small><h4>December 17, 2026</h4>'
                              f'</div><a download href="{pdf}">PDF</a>'),
            base + pdf: b"%PDF-1.4\n%%EOF",
        }
        self.pdf = base + pdf
        self.card = base + card
        mock = patch("adapters.south_sudan_contract.download", side_effect=lambda url, **kw: self.pages[url])
        mock.start()
        self.addCleanup(mock.stop)
        reader = patch("adapters.south_sudan_contract.pdf_deadline", return_value=None)
        self.deadline = reader.start()
        self.addCleanup(reader.stop)

    def test_procurement_details(self):
        bid = bid_status("492", "SS-123")["bid"]
        self.assertEqual(bid["procurement_type"], "Goods")
        self.assertEqual(bid["procurement_method"], "National Competitive Bidding")
        self.assertEqual(bid["procuring_entity"], "Women’s Project")
        page = self.pages[self.card]
        self.pages[self.card] = page.replace(b"Goods", b"Goods|Works")
        with self.assertRaises(ValueError):
            bid_status("492", "SS-123")
        for field in (b"Type:", b"Method:", b"Procuring Entity"):
            self.pages[self.card] = page.replace(field, b"Other")
            with self.assertRaises(ValueError):
                bid_status("492", "SS-123")

    def test_pdf_comparison(self):
        self.deadline.return_value = "2026-12-17T1700"
        bid = bid_status("492", "SS-123")["bid"]
        self.assertEqual(bid["pdf_deadline"], "2026-12-17T17:00")
        self.assertTrue(bid["pdf_matches_card"])
        self.assertFalse(bid["pdf_matches_list"])

    def test_submission_instructions(self):
        text = "Submit the proposal by email by 12 January 2027 at 5 pm"
        self.assertEqual(submission_deadline(text), "2027-01-12T1700")
        self.assertEqual(submission_deadline(text.replace("5 pm", "12:30 am")), "2027-01-12T0030")
        self.assertIsNone(submission_deadline(text + ". " + text.replace("5 pm", "6 pm")))
        self.assertIsNone(submission_deadline("Submit bids by email. Work ends by 12 January 2027 at 5 pm"))
        self.assertIsNone(submission_deadline(text.replace("12 January", "31 February")))

    def test_deadlines_and_replacement(self):
        first = bid_status("492", "SS-123")["bid"]
        self.assertEqual(first["status"], "Closed")
        self.assertEqual(first["list_deadline"], "2026-12-18T02:00")
        self.assertEqual(first["card_deadline"], "2026-12-17")
        self.assertFalse(first["dates_match"])
        self.assertIsNone(first["pdf_deadline"])
        self.assertIsNone(first["pdf_matches_list"])
        self.pages[self.pdf] = b"%PDF-1.5\n%%EOF"
        self.assertNotEqual(first["pdf_sha256"], bid_status("492", "SS-123")["bid"]["pdf_sha256"])

    def test_reject_ambiguous_stage_wrong_number_and_partial_pdf(self):
        with self.assertRaises(ValueError):
            bid_status("492", "SS-124")
        self.pages[self.pdf] = b"%PDF-1.4"
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            bid_status("492", "SS-123")
        closed = f"https://{HOST}/closed-bids"
        self.pages[f"https://{HOST}/current-bids"] = self.pages[closed].replace(b"closed-bids", b"current-bids")
        with self.assertRaises(ValueError):
            bid_status("492", "SS-123")
