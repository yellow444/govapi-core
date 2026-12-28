from unittest import TestCase
from unittest.mock import patch

from adapters.djibouti_cnmp import BASE, DjiboutiProcurement
from adapters.submission_status import SubmissionStatusError


def row(lot, supplier="STCD", number="01928"):
    label = f'<span class="t-nature-chip">Lot N° {lot}</span>' if lot else ""
    return (f'<tr><td><a href="{BASE}/marche/cnmp-test">Award</a>'
            f'<span class="t-ref-chip">N° {number}</span><span>Office</span>{label}</td>'
            f'<td><span>{supplier}</span> Nationalité : Djibouti</td>'
            '<td>6 550 000 DJF</td><td>30/09/2026</td></tr>')


def grid(lot, supplier="STCD"):
    label = f"Lot concerné : {lot}" if lot else ""
    return (f'<div class="attr-details-grid"><div>{label}</div>'
            f"<div>Date d'attribution : 30/09/2026</div>"
            f"<div>Attributaire(s) Retenu(s) : {supplier} (Djibouti)</div>"
            "<div>Montant Validé : 6 550 000 DJF</div></div>")


def card(*grids):
    return ('<span class="tender-ref-badge">N° 01928</span>'
            '<span class="tender-status-chip">Attribué</span>' + "".join(grids))


class DjiboutiTests(TestCase):
    def test_split_register_and_reordered_lots(self):
        first = row(3) + f'<a href="{BASE}/attribution?page=2">Next</a>'
        second = row(1, "MARILL") + row(2) + row(None, number="01929")
        detail = card(grid(1, "MARILL"), grid(2), grid(3))
        with patch("adapters.djibouti_cnmp._download", side_effect=[first, second, detail]) as read:
            result = DjiboutiProcurement().status("01928")
        self.assertEqual([call.args[0] for call in read.call_args_list],
                         ["/attribution", "/attribution?page=2", "/marche/cnmp-test"])
        self.assertEqual(result["state"], "Attribué")
        self.assertEqual([r["lot"] for r in result["lots"]], [1, 2, 3])
        self.assertEqual(result["lots"][1], {"lot": 2, "supplier": "STCD", "amount": 6550000,
                                             "currency": "DJF", "award_date": "2026-09-30"})

    def test_single_unnumbered_award(self):
        with patch("adapters.djibouti_cnmp._download", side_effect=[row(None), card(grid(None))]):
            self.assertIsNone(DjiboutiProcurement().status("01928")["lots"][0]["lot"])

    def test_incomplete_or_inconsistent_results(self):
        detail = card(grid(1), grid(2))
        for bad in (card(grid(1)), card(grid(1), grid(1)), detail.replace("01928", "01929"),
                    detail.replace("STCD", "Other"), detail.replace("6 550", "6 500"),
                    detail.replace("30/09", "31/09"), detail.replace("Attribué", "")):
            with self.subTest(bad=bad), patch("adapters.djibouti_cnmp._download",
                                              side_effect=[row(1) + row(2), bad]):
                with self.assertRaises(SubmissionStatusError):
                    DjiboutiProcurement().status("01928")
        with self.assertRaises(ValueError):
            DjiboutiProcurement().status("1928")
