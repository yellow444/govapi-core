import unittest

from adapters.south_sudan_contract import contract, selector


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
        for ref in (URL + "|null", REFERENCE.replace(".gov.ss", ".gov.ss.example"), URL):
            with self.assertRaises(ValueError):
                selector(ref)
