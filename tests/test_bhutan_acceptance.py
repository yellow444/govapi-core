from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from adapters import bhutan_acceptance as bt
from adapters.submission_status import SubmissionStatusError


TENDER, CONTRACT, SUPPLIER = "777", "Example/2099/07", "Example Supplier Ltd"
PAGE = f"""Letter of Acceptance (LOA) of Tender/Proposal ID : {TENDER}  Save As PDF Print Go Back To Dashboard
Contract No: {CONTRACT}   Date: 05-Feb-2099
To
Name : {SUPPLIER}
Address : Example address
This is to notify you that your Bid dated 03-Feb-2099 for the execution of the Works for example works
for the Contract Price of the equivalent of Nu. 100 in BTN, {bt.OPERATIVE}
You are hereby instructed to complete the following process within 15 days
(a) confirm your acceptance of this Letter of Acceptance;
(b) furnish the Performance Security; and,
(c) execute the signing of the contract
Authorized Signature :
Name : [Example officer]
Title of Signatory : [Chief Engineer]
{bt.AUTHORITY}
"""


class BhutanLetterTests(unittest.TestCase):
    def test_agency_acceptance_and_letter_date(self):
        self.assertEqual(bt.acceptance([PAGE, "Conditions"], TENDER, CONTRACT, SUPPLIER),
                         {"state": bt.BHUTAN_ACCEPTED, "source": bt.BHUTAN_SOURCE, "decision_date": "2099-02-05", "events": []})

    def test_only_the_named_tender_contract_supplier_and_issuer(self):
        for ref, contract, supplier in (("77", CONTRACT, SUPPLIER), (TENDER, CONTRACT.lower(), SUPPLIER),
                                       (TENDER, CONTRACT, "Example Supplier"), (TENDER, CONTRACT, "[Example officer]")):
            with self.subTest(supplier=supplier), self.assertRaises(SubmissionStatusError):
                bt.acceptance([PAGE], ref, contract, supplier)
        for text in (PAGE.replace(bt.AUTHORITY, "Name of Agency : [Other]"),
                     PAGE.replace("is hereby accepted", "is being reviewed"),
                     PAGE.replace("05-Feb-2099", "35-Feb-2099"), PAGE.replace("05-Feb-2099", "01-Feb-2099"),
                     PAGE.replace("To\n", "Name of recipient unavailable\n")):
            with self.assertRaises(SubmissionStatusError):
                bt.acceptance([text], TENDER, CONTRACT, SUPPLIER)
        with self.assertRaises(SubmissionStatusError):
            bt.acceptance([PAGE, PAGE], TENDER, CONTRACT, SUPPLIER)

    def test_pinned_source_and_fixed_origin(self):
        digest = sha256(b"%PDF-test").hexdigest()
        ref = "|".join(("2099/02/Example.pdf", digest, TENDER, CONTRACT, SUPPLIER))
        with patch.object(bt, "download_decision_pdf", return_value=b"%PDF-replaced") as get:
            with self.assertRaises(SubmissionStatusError):
                bt.BhutanAcceptance().status(ref)
            get.assert_called_once_with("www.moit.gov.bt", "/wp-content/uploads/2099/02/Example.pdf", "Bhutan Ministry")
            for bad in ("2099/02/../Example.pdf", "https://example.org/Example.pdf", "/../Example.pdf"):
                with self.assertRaises(ValueError):
                    bt.BhutanAcceptance().status(ref.replace("2099/02/Example.pdf", bad))
        with TemporaryDirectory() as folder, patch.object(bt, "download_decision_pdf") as get:
            (Path(folder) / (digest + ".pdf")).write_bytes(b"%PDF-replaced")
            with self.assertRaises(SubmissionStatusError):
                bt.BhutanAcceptance(folder).status(ref)
            get.assert_not_called()
