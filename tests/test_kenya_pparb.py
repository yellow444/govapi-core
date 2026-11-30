import unittest
from unittest.mock import patch

from adapters.kenya_pparb import KenyaProcurementReview, SubmissionStatusError, _result
from public_case_watch import KENYA_REVIEW_STATES


class KenyanReviewDecision(unittest.TestCase):
    first = ("1 REPUBLIC OF KENYA PUBLIC PROCUREMENT ADMINISTRATIVE REVIEW BOARD "
             "APPLICATION NO. 987/2099 FILED ON 14TH FEBRUARY 2099")
    last = ("19 67. In exercise of the powers conferred upon it by Section 173 of the Public Procurement "
            "and Asset Disposal Act, No. 33 of 2015, the Board makes the following orders in the instant "
            "Request for Review: A. The Request for Review dated 14th February 2099 is hereby struck out. "
            "Dated at NAIROBI, this 1st day of March 2099. PANEL CHAIRPERSON SECRETARY PPARB PPARB")

    def test_exact_case_and_signed_date(self):
        self.assertEqual(_result(self.first, self.last, "987", "2099"),
                         {"state": KENYA_REVIEW_STATES["struck out"], "decision_date": "2099-03-01", "events": []})
        self.assertEqual(_result(self.first, self.last.replace("struck out", "dismissed"), "987", "2099")["state"],
                         KENYA_REVIEW_STATES["dismissed"])
        for text in [self.last.replace("struck out", "allowed in part"), "The applicant cited an order: " + self.last]:
            self.assertEqual(_result(self.first, text, "987", "2099")["state"], KENYA_REVIEW_STATES["published"])

    def test_mismatched_case_or_signatures_or_date_fails(self):
        for first, last in [(self.first.replace("987/", "998/"), self.last),
                            (self.first, self.last + " Dated at Nairobi, this 2nd day of March 2099."),
                            (self.first, self.last.replace("March", "February").replace("1st day", "31st day")),
                            (self.first, self.last.replace("SECRETARY", "")), ("", self.last)]:
            with self.subTest(first=first, last=last), self.assertRaises(SubmissionStatusError):
                _result(first, last, "987", "2099")

    def test_only_numeric_document_and_application_accepted(self):
        with patch("adapters.kenya_pparb.read_decision_pages") as download:
            for value in ["https://invalid.example/", "1|987/2099?x", "00|987/2099"]:
                with self.assertRaises(ValueError):
                    KenyaProcurementReview().status(value)
            download.assert_not_called()
