from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adapters.liechtenstein_fma import FmaTrustLicence, binding, selector, trust_change
from adapters.submission_status import SubmissionStatusError


REF = "0" * 64 + "|2099-06-30|Synthetic Trustee AG|2099-04-12"
TITLE = "Erteilte Bewilligungen vom 01.04.2099 bis 30.06.2099"
HEADER = "Kategorie    Finanzintermediär    Datum    Bemerkungen"
ROW = "Treuhandgesellschaften    Synthetic Trustee AG    12.04.2099    Eingeschränkt erteilt"
LAW = " " * ROW.index("Eingeschränkt") + "(nach TrHG)"


def report(title=TITLE, row=ROW, law=LAW):
    return "\n".join([title, "Stand: 30. Juni 2099", HEADER, row, law, "www.fma-li.li"])


class TrustCompanyTests(unittest.TestCase):
    def test_restricted_grant_and_report_date(self):
        out = trust_change([report()], selector(REF))
        self.assertEqual(out["state"], "Trust company licence granted with restrictions")
        self.assertEqual(out["licence_change_date"], "2099-04-12")
        self.assertEqual(out["report_as_of"], "2099-06-30")
        self.assertNotIn("Synthetic Trustee AG", repr(out))
        self.assertNotEqual(binding(REF), binding(REF.replace("Trustee", "Other")))

    def test_individual_or_other_law_cannot_match(self):
        for page in (report(row=ROW.replace("Treuhandgesellschaften", "Treuhänder")),
                     report(law=LAW.replace("TrHG", "VersAG")), report(law="(nach TrHG)"),
                     report(law="  another part of the corporate name  " + LAW),
                     report(title=TITLE.replace("Erteilte", "Erloschene")),
                     report(row=ROW.replace("2099    Eingeschränkt", "2098    Eingeschränkt")),
                     report(row=ROW.replace("Trustee", "Other")),
                     report().replace("Stand: 30. Juni", "Stand: 29. Juni"),
                     report().replace("www.fma-li.li", "other"),
                     report(row=ROW+"\n"+LAW+"\n"+ROW)):
            with self.subTest(), self.assertRaises(SubmissionStatusError):
                trust_change([page], selector(REF))

    def test_wrong_digest_or_non_quarter_end(self):
        with self.assertRaises(ValueError):
            selector(REF.replace("06-30", "06-29"))
        with TemporaryDirectory() as folder:
            (Path(folder) / ("0" * 64 + ".pdf")).write_bytes(b"%PDF-1.6 synthetic placeholder")
            with self.assertRaises(SubmissionStatusError):
                FmaTrustLicence(folder).status(REF)
