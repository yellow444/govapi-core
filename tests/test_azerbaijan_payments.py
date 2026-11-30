from datetime import datetime
from io import BytesIO
from importlib.util import find_spec
import unittest
from unittest.mock import patch

from adapters.azerbaijan_payments import MIME, PAGE, PaymentLicence, binding, selected, website
from adapters.submission_status import SubmissionStatusError


HOLDER = '"Fictional Payment Institution" LLC'
NUMBER = "ÖT-999"
ASSET = "/assets/00000000000000000000.xlsx"
ISSUED = f"issued|{NUMBER}|{HOLDER}|2024-01-06"
REVOKED = f"revoked|{NUMBER}|{HOLDER}|2025-03-07"


def workbook(revocation=None, duplicate=False, holder=HOLDER):
    from openpyxl import Workbook

    book = Workbook()
    sheet = book.active
    sheet.title = "Payment institutions"
    sheet.append(["№", "Name of the institution", "TIN", "License", None, None])
    sheet.append([None, None, None, "number", "date of issue", "revocation date"])
    sheet.append(["header"])
    sheet.append(["header"])
    sheet.append([1, holder, "", NUMBER, datetime(2024, 1, 6), revocation])
    if duplicate:
        sheet.append([2, holder, "", NUMBER, "06.01.2024", revocation])
    result = BytesIO()
    book.save(result)
    book.close()
    return result.getvalue()


def page(card=True, revoked=False, asset="https://uploads.cbar.az" + ASSET):
    def card_html(legal, number):
        return (f"<dt>{legal}</dt><dd><table><tr><td>License number</td><td>{number}</td></tr>"
                "<tr><td>License issue date</td><td>06.01.2024</td></tr></table></dd>")
    cards = card_html(HOLDER, NUMBER) if card else card_html("Other invented company", "ÖT-998")
    withdrawn = f"<li>{HOLDER}</li>" if revoked else ""
    return (f"<html><title>Central Bank of the Republic of Azerbaijan - Payment institutions</title>"
            f"<div id='urlEncode'><dl>{cards}</dl><p>List of payment institutions whose licenses have been revoked</p>"
            f"<ul>{withdrawn}</ul><a class='download_item' href='{asset}'>Details 20 kB</a></div></html>").encode()


@unittest.skipUnless(find_spec("openpyxl") and find_spec("bs4"), "Install openpyxl and beautifulsoup4 for the register fixtures.")
class PaymentLicenceTests(unittest.TestCase):
    def lookup(self, selector, html, xlsx):
        with patch("adapters.azerbaijan_payments.read_https", side_effect=[html, xlsx]) as fetch:
            out = PaymentLicence().status(selector)
            self.assertEqual([call.args for call in fetch.call_args_list],
                             [("www.cbar.az", PAGE, "text/html"), ("uploads.cbar.az", ASSET, MIME)])
            return out

    def test_licence_events(self):
        result = self.lookup(ISSUED, page(), workbook())
        self.assertEqual(result["licence_issue_date"], "2024-01-06")
        self.assertNotIn("licence_revocation_date", result)
        undated = ISSUED.rsplit("|", 1)[0]
        self.assertEqual(self.lookup(undated, page(), workbook()), result)
        with self.assertRaisesRegex(ValueError, "before archiving"):
            binding(undated)
        revoked_page = page(card=False, revoked=True)
        revoked_book = workbook("07.03.2025")
        self.assertEqual(self.lookup(REVOKED, revoked_page, revoked_book)["licence_revocation_date"], "2025-03-07")
        self.assertEqual(self.lookup(ISSUED, revoked_page, revoked_book)["licence_issue_date"], "2024-01-06")
        self.assertNotEqual(binding(ISSUED), binding(REVOKED))

    def test_mismatch_or_ambiguous(self):
        for selector, html, sheet in (
            (REVOKED, page(), workbook()), (ISSUED, page(), workbook(duplicate=True)),
            (REVOKED, page(revoked=True), workbook("07.03.2025")), (REVOKED, page(card=False), workbook("07.03.2025")),
            (REVOKED, page(card=False, revoked=True), workbook("06.03.2025")),
            (ISSUED, page().replace(NUMBER.encode(), b"other"), workbook()),
            (ISSUED, page().replace(b"06.01.2024", b"04.01.2024"), workbook()), (ISSUED, page(), workbook(holder="Other")),
            (ISSUED, page(), b"invalid"), (REVOKED, page(card=False, revoked=True), workbook("07.03.25")),
        ):
            with self.subTest(), self.assertRaises(SubmissionStatusError):
                self.lookup(selector, html, sheet)

    def test_links_and_selection(self):
        for asset in ("https://example.invalid" + ASSET, "https://uploads.cbar.az" + ASSET + "?query",
                      "https://uploads.cbar.az@other.invalid" + ASSET):
            with self.subTest(), self.assertRaises(ValueError):
                website(page(asset=asset))
        for bad in (ISSUED.replace("issued", "current"), ISSUED.replace("2024-", "24-"), ISSUED.replace(HOLDER, " ")):
            with self.subTest(), self.assertRaises(ValueError):
                selected(bad)
