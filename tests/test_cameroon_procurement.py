from unittest import TestCase
from unittest.mock import patch

from adapters.cameroon_procurement import ARMP
from adapters.submission_status import SubmissionStatusError
from public_case_watch import cm_changes, cm_event


REFERENCE = "010/MO/AONO/CIPM/2026|CNDDR|acquisition du materiel informatique"
TITLE = "N°010/MO/AONO/CIPM/2026 pour l’acquisition du matériel informatique du CNDDR"
AO = "Avis d’appel d’offres " + TITLE
COMM = "Portant attribution du marché " + TITLE


def row(kind, number, title):
    return f"""<li>{title} MO/AC: CNDDR Type: Publié le : 01-10-2026
    <a href="/details?type_publication={kind}&amp;id_publication={number}">Details</a></li>"""


def journal(rows):
    return f'<ul id="tout_les_avis">{rows}</ul><ul id="my_pagination"></ul>'.encode()


def page(kind, number, title, table=""):
    return f"""<div class="inner-body"><div class="entete_avis">{title}</div>
    <a href="/0903_publications_dl?type_publication={kind}&amp;id_publication={number}">PDF</a>
    {table}</div>""".encode()


TABLE = """<table><tr><th>NO LOT</th><th>NOM ET ADRESSE</th><th>MONTANT PROPOSE TTC EN FCFA</th>
<th>MONTANT CORRIGE TTC EN FCFA</th></tr><tr><td>UNIQUE</td><td>Example Ltd</td>
<td>45 000 000</td><td>44 921 475</td></tr></table>"""
INVITATION = row("AO", "63946", AO)
AWARD = row("COMM", "37244", COMM)
NOTICE = page("AO", "63946", AO)
DECISION = page("COMM", "37244", COMM, "<table><tr><td>Metadata</td></tr></table>" + TABLE)


class ARMPTests(TestCase):
    def test_search_and_corrected_total(self):
        with patch("adapters.cameroon_procurement.download",
                   side_effect=[journal(INVITATION + AWARD + AWARD), DECISION, NOTICE]) as download:
            result = ARMP().status(REFERENCE)
        self.assertEqual(download.call_args_list[0].args[0],
                         "/recherche_avancee?mots_cles=010%2FMO%2FAONO%2FCIPM%2F2026")
        self.assertEqual(result["state"], "Award published")
        self.assertEqual(result["observation"], "63946|37244~2026-10-01~Example Ltd~44921475")

    def test_invitation_and_new_decisions(self):
        with patch("adapters.cameroon_procurement.download", side_effect=[journal(INVITATION), NOTICE]):
            result = ARMP().status(REFERENCE)
        self.assertEqual(result["state"], "Invitation published")
        first = cm_event("1." + result["observation"])
        second = cm_event("2.63946|37244~2026-10-01~Example Ltd~44921475")
        self.assertEqual(cm_changes(first, second)["37244"]["new_decision"], second["decisions"][0])
        third = cm_event("3.63946|37244~2026-10-01~Other Ltd~49")
        self.assertEqual(cm_changes(second, third)["37244"], {
            "supplier": {"old": "Example Ltd", "new": "Other Ltd"},
            "amount_fcfa": {"old": "44921475", "new": "49"},
        })

    def test_reject_incomplete_or_wrong_results(self):
        for before, after in (("010/MO", "1010/MO"), ("CNDDR", "Other"), ("informatique", "mobilier"),
                              ("37244", "37245"), ("UNIQUE", "1"), ("44 921 475", "44 92 475"),
                              ("attribution", "annulation"), ("CORRIGE", "PROPOSE")):
            with self.subTest(field=before), patch("adapters.cameroon_procurement.download",
                    side_effect=[journal(INVITATION + AWARD), DECISION.replace(before.encode(), after.encode()), NOTICE]):
                with self.assertRaises(SubmissionStatusError):
                    ARMP().status(REFERENCE)
        with patch("adapters.cameroon_procurement.download",
                   return_value=journal(INVITATION + AWARD).replace(b"</ul>", b"<a>Next</a></ul>")):
            with self.assertRaises(SubmissionStatusError):
                ARMP().status(REFERENCE)
