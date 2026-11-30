import unittest
from unittest.mock import patch

from adapters.uganda_ppda import SubmissionStatusError, UgandaProcurementAppeal, _result, document_reference
from public_case_watch import UGANDA_APPEAL_STATES


class UgandanAppeal(unittest.TestCase):
    first = ("THE REPUBLIC OF UGANDA\nPUBLIC PROCUREMENT AND DISPOSAL OF PUBLIC ASSETS\n"
             "APPEALS TRIBUNAL\nAPPLICATION NO. 876 OF 2099\nBETWEEN")
    disposition = "G. DISPOSITION\n1. The Application is struck out.\n2. Each party shall bear its own costs."
    signing = "Dated at Kampala, this 9th day of July 2099.\nCHAIRPERSON\nMEMBER"
    ref = "876/2099|https://www.pat.go.ug/sites/default/files/2099-07/Sample%20Decision.pdf"

    def test_number_and_date_come_from_signed_order(self):
        self.assertEqual(_result(self.first, self.disposition, self.signing, "876/2099"),
                         {"state": UGANDA_APPEAL_STATES["struck out"], "decision_date": "2099-07-09", "events": []})
        for unverifiable in ["An earlier application was struck out.", "G. DISPOSITION\n1. The relief is varied."]:
            self.assertEqual(_result(self.first, unverifiable, self.signing, "876/2099")["state"],
                             UGANDA_APPEAL_STATES["published"])

    def test_wrong_identity_missing_signature_or_multiple_dates_fail(self):
        for number, signing in [("877/2099", self.signing), ("876/2099", self.signing.replace("MEMBER", "")),
                                ("876/2099", self.signing + "\n" + self.signing)]:
            with self.assertRaises(SubmissionStatusError):
                _result(self.first, self.disposition, signing, number)

    def test_exact_government_download_only_and_canonical_spaces(self):
        self.assertEqual(document_reference(self.ref), document_reference(self.ref.replace("%20", " ")))
        for invalid in [self.ref.replace("www.pat.go.ug", "other.test"), self.ref.replace("https:", "http:"),
                        self.ref.replace("Sample", "..%2F"), self.ref.replace("Sample", "..%5C"),
                        self.ref + "?a=b", self.ref.replace(".pdf", ".html")]:
            with patch("adapters.uganda_ppda.read_decision_pages") as read, self.assertRaises(ValueError):
                UgandaProcurementAppeal().status(invalid)
            read.assert_not_called()
