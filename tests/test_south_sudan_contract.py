import unittest
from unittest.mock import patch

from adapters.submission_status import SubmissionStatusError

from adapters.south_sudan_contract import PPDAA, contract, selector
from public_case_watch import SS_PROVIDERS, SS_SUSPENDED


class RegistrationTests(unittest.TestCase):
    def test_exact_lookup_and_complete_lists(self):
        number = "PPDAA/LG5-019"
        empty = f'<link rel="canonical" href="{SS_SUSPENDED}">No providers at the moment!'.encode()

        def page(url, count, registration):
            return f"""<link rel="canonical" href="{url}"><header>Showing {count}</header>
                <table><thead><tr><th>Registered Name</th><th>PPDAA Registration Number</th>
                <th>Category</th><th>Eligibility Ceiliing</th><th>Contact</th><th>Country</th>
                <th>Valid Until</th></tr></thead><tbody><tr><td>Example</td><td>{registration}</td>
                <td>LG4</td><td>400,000 USD equivalent</td><td>Private</td><td>SS</td><td></td>
                </tr></tbody></table>""".encode()

        first = page(SS_PROVIDERS, "1 - 1 of 2", number + "0")
        second = page(SS_PROVIDERS, "2 - 2 of 2", number)
        suspended = page(SS_SUSPENDED, "1 - 1 of 1", number)
        with patch("adapters.south_sudan_contract.download", side_effect=[first, second, empty]) as fetch:
            result = PPDAA().status(number)
            self.assertEqual(fetch.call_args_list[1].args[0], SS_PROVIDERS + "?page=1")
            self.assertEqual(result["registration"], {
                "registration_number": number, "status": "Active", "name": "Example", "category": "LG4",
                "eligibility_ceiling": "400,000 USD equivalent", "valid_until": None})
        for last, state in ((empty, "Unlisted"), (suspended, "Suspended")):
            other = page(SS_PROVIDERS, "1 - 1 of 1", number + "0")
            with patch("adapters.south_sudan_contract.download", side_effect=[other, last]):
                self.assertEqual(PPDAA().status(number)["state"], state)
        with patch("adapters.south_sudan_contract.download", side_effect=[first, first, suspended]):
            with self.assertRaises(SubmissionStatusError):
                PPDAA().status(number)
        with patch("adapters.south_sudan_contract.download", side_effect=[first, second, suspended]):
            with self.assertRaises(SubmissionStatusError):
                PPDAA().status(number)


URL = "https://tenderportal.ppdaa.gov.ss/484/contract_award/example"
REFERENCE = URL + "|SS-123"
PAGE = f"""
<link rel="canonical" href="{URL}">
<h1>Intention to Award</h1>
<small>BID NUMBER: SS-123</small>
<div class="cat-wrap"><span><small>Status:</small> Awarded</span></div>
<div class="cat-wrap"><span><small>Amount:</small> 118,078.00 USD</span></div>
<div class="cat-wrap"><span><small>Provider:</small> ACME  Trading</span></div>
<div class="when"><small>Date of Contract Award</small><h4>September 28, 2026</h4></div>
<div class="when"><small>Date Signed</small><h4>September 15, 2026</h4></div>
"""


class ContractTests(unittest.TestCase):
    def test_lookup_by_id_and_legacy_url(self):
        listing = b'<link rel="canonical" href="https://tenderportal.ppdaa.gov.ss/awarded-contracts">'
        card = (b'<a class="card-to" href="/484/contract_award/example">'
                b'<div class="cat-wrap"><span>Bid Number: SS-123</span></div></a>')
        first = listing + b'<a href="?page=1">Next</a>'
        for reference in ("484|SS-123", REFERENCE):
            with self.subTest(reference=reference), patch("adapters.south_sudan_contract.download",
                                                          side_effect=[first, listing + card, PAGE.encode()]) as read:
                result = PPDAA().status(reference)
                self.assertEqual(result["bid_number"], "SS-123")
                self.assertEqual(result["source_url"], URL)
                self.assertEqual([call.args[0] for call in read.call_args_list],
                                 ["https://tenderportal.ppdaa.gov.ss/awarded-contracts",
                                  "https://tenderportal.ppdaa.gov.ss/awarded-contracts?page=1", URL])
        for bad in (listing, listing + card * 2, listing + card.replace(b"SS-123", b"SS-999"),
                    listing + card.replace(b"/484/", b"/485/"), listing + card.replace(b"example", b"../other")):
            with self.subTest(bad=bad), patch("adapters.south_sudan_contract.download", return_value=bad):
                with self.assertRaises(SubmissionStatusError):
                    PPDAA().status("484|SS-123")
        with patch("adapters.south_sudan_contract.download",
                   side_effect=[listing + card, PAGE.replace("SS-123", "SS-999").encode()]):
            with self.assertRaises(SubmissionStatusError):
                PPDAA().status("484|SS-123")

    def test_explicit_status_and_normalized_fields(self):
        result = contract(PAGE.encode(), REFERENCE)
        self.assertEqual(result["record_id"], "484")
        self.assertEqual(result["state"], "Awarded")
        self.assertEqual(result["contract"], {
            "status": "Awarded", "provider": "ACME Trading", "amount": "118078.00", "currency": "USD",
            "award_date": "2026-09-28", "signing_date": "2026-09-15",
        })
        other = PAGE.replace("118,078.00", "118078")
        self.assertEqual(contract(other.encode(), REFERENCE), result)

    def test_reject_wrong_identity_and_incomplete_pages(self):
        for old, new in (("484", "485"), ("SS-123", "SS-124"), ("Provider:", "Other:"),
                         ("118,078", "11,8078"), ("September 15", "September 31"),
                         ("Awarded", "null"), ("Date Signed", "Date of Contract Award")):
            with self.subTest(field=old), self.assertRaises(ValueError):
                contract(PAGE.replace(old, new).encode(), REFERENCE)
        for ref in ("484|Nil", "0484|SS-123", URL + "|null", REFERENCE.replace(".gov.ss", ".gov.ss.example"), URL):
            with self.assertRaises(ValueError):
                selector(ref)
