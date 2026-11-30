from unittest import TestCase
from unittest.mock import patch
from uuid import UUID

from adapters import turkiye_rekabet as reader
from adapters.submission_status import SubmissionStatusError
from public_case_watch import REKABET_APPROVAL


FILE = "2098-9-123"
DECISION = "98-1/12-3"
KEY = str(UUID(int=17))
PATH = "/Karar?kararId=" + KEY
TITLE = "Örnek işletmenin devralınması talebi."
REFERENCE = "|".join((FILE, DECISION, KEY))
CARD = f"""<div class="karar-single"><h4>Kurul Kararı</h4><table>
<tr><th>Kurul Karar No : {DECISION}</th><th>Kurul Karar Türü : Birleşme ve Devralma</th>
<th>Kurul Karar Tarihi : 4.3.2098</th></tr><tr><td><a href="{PATH}">{TITLE}</a></td></tr>
</table></div><div class="karar-single"><h4>Davalar</h4><table>
<tr><td><a href="/unrelated">Another proceeding</a></td></tr></table></div>"""
FIRST = (f"Rekabet Kurumu Başkanlığından, REKABET KURULU KARARI Dosya Sayısı : {FILE} (Devralma) "
         f"Karar Sayısı : {DECISION} Karar Tarihi : 04.03.2098 A. ÜYELER D. DOSYA KONUSU: "
         f"{TITLE} (3) E. DOSYA EVRELERİ")
END = ("H. SONUÇ (9) Örnek işlem izne tabi olduğuna; işlem sonucunda incelemede açıklanan gerekçe "
       "nedeniyle işleme izin verilmesine, gerekçeli kararın tebliğinden itibaren 60 gün içinde "
       "Ankara İdare Mahkemelerinde yargı yolu açık olmak üzere OYBİRLİĞİ ile karar verilmiştir.")


class DecisionTests(TestCase):
    def lookup(self, card=CARD, first=FIRST, last=END):
        with patch.object(reader, "read_card", return_value=card.encode()) as fetch_card, \
                patch.object(reader, "read_decision_pages", return_value=[first, "", last]) as fetch_pdf:
            result = reader.TurkiyeMergerDecision().status(REFERENCE)
            fetch_card.assert_called_once_with("/tr/KararlaIlgiliDavalar?kararId=" + KEY)
            fetch_pdf.assert_called_once_with(reader.HOST, PATH, "Rekabet", (0, -2, -1))
            return result

    def test_same_card_original_and_operating_clause(self):
        result = self.lookup()
        self.assertEqual(result["state"], REKABET_APPROVAL)
        self.assertEqual(result["decision_date"], "2098-03-04")
        self.assertEqual(result["events"], [])

    def test_mismatch_in_card_or_original(self):
        for old, replacement in (("Kurul Kararı", "Davalar"), ("Birleşme ve Devralma", "Rekabet İhlali"),
                                 (DECISION, DECISION + "1"), (PATH, "https://example.org" + PATH),
                                 (TITLE, "Other transaction"), ("4.3.2098", "5.3.2098")):
            with self.subTest(change=old), self.assertRaises(SubmissionStatusError):
                self.lookup(card=CARD.replace(old, replacement))
        for old in (FILE, DECISION, "DOSYA KONUSU", "04.03.2098"):
            with self.subTest(change=old), self.assertRaises(SubmissionStatusError):
                self.lookup(first=FIRST.replace(old, "unknown"))

    def test_positive_request_cannot_replace_a_matching_disposition(self):
        for modified in (END.replace("SONUÇ", "TALEP"), END.replace("izin verilmesine", "izin verilmemesine"),
                         END.replace("Örnek işlem", "şartıyla örnek işlem"), END.replace("OYBİRLİĞİ", "VOTE"),
                         END + " More instructions.", END + END):
            with self.subTest(), self.assertRaises(SubmissionStatusError):
                self.lookup(first=FIRST + " İşleme izin verilmesine.", last=modified)

    def test_invalid_reference_never_connects(self):
        for value in (REFERENCE + "/more", FILE, REFERENCE.replace(KEY, "https://example.org/")):
            with self.subTest(value=value), patch.object(reader, "read_card") as fetch:
                with self.assertRaises(ValueError):
                    reader.TurkiyeMergerDecision().status(value)
                fetch.assert_not_called()
