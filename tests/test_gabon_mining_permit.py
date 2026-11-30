import unittest
from unittest.mock import patch

from adapters import gabon_mining_permit as ga
from adapters.submission_status import SubmissionStatusError


SLUG = "999999-000987-pr-example"
PERMIT = "G9-888"
COMPANY = "Example Mining SA"
TARGET = "permis d'exploitation minière à grande échelle"
GRANT = f"attribution du {TARGET} numéro {PERMIT} dénommé « Exemple » au bénéfice de la société {COMPANY}"
PRIOR = f"annulation de l'arrêté n°001234/MM/EXAMPLE du 03 mars 2097 portant {GRANT.replace('grande', 'petite')}"
REQUEST = f"Vu la demande d'un permis d'exploitation du gisement formulée en date du 5 avril 2097 par la société {COMPANY} ;"


def article(annul=False):
    kind, subject = ("Arrêté", PRIOR) if annul else ("Décret", GRANT)
    if annul:
        body = [f"Article 1er : Le présent arrêté, pris conformément aux dispositions de la loi, porte {subject}."]
    else:
        body = [REQUEST, f"Article 1 er : Le présent décret, pris en application de la loi, porte attribution du {TARGET} "
                f"valable pour le fer, au bénéfice de la société {COMPANY}.",
                f"Ledit {TARGET} dénommé « Exemple » porte le numéro {PERMIT} et se situe à Exemple."]
    body.extend(["Article 2 : Autres dispositions.", "Fait à Libreville, le 5 mai 2098"])
    return ('<section class="rechercheAvance"><h2 class="titleSummary">Journal officiel n°101 du 7 août 2098</h2>'
            f"<div><h3>{kind} N° 000987/PR/EXAMPLE du 05/05/2098 portant {subject}</h3>"
            + "".join(f"<p>{text}</p>" for text in body) + "</div></section>")


class GabonMiningPermitTests(unittest.TestCase):
    def test_selected_original_with_separate_dates(self):
        for annul in (True, False):
            with self.subTest(annul=annul), patch.object(ga, "download", return_value=article(annul)) as get:
                status = ga.GabonMiningPermit().status(f"{SLUG}|{PERMIT}|{COMPANY}")
                get.assert_called_once_with(SLUG)
                self.assertEqual(status["state"], ga.ANNULLED if annul else ga.GRANTED)
                self.assertEqual((status["decision_date"], status["publication_date"]), ("2098-05-05", "2098-08-07"))
                self.assertEqual(status.get("application_dated_on"), None if annul else "2097-04-05")
                self.assertNotIn(COMPANY, repr(status))
                self.assertNotIn(PERMIT, repr(status))
                self.assertEqual(status["events"], [])

    def test_wrong_decision_party_permit_or_chronology(self):
        for source in (article().replace(REQUEST, REQUEST.replace(COMPANY, "Unrelated company")),
                       article().replace("au bénéfice de la société " + COMPANY + ".</p>", "au bénéfice de la société Autre.</p>"),
                       article().replace("porte le numéro " + PERMIT, "porte le numéro G9-999"),
                       article(True).replace("001234/MM/EXAMPLE", "001235/MM/EXAMPLE", 1),
                       article(True).replace("porte annulation", "mentionne une annulation"),
                       article(True).replace("05/05/2098", "04/05/2098"),
                       article().replace("000987/PR/EXAMPLE", "000888/PR/EXAMPLE"),
                       article().replace("7 août 2098", "7 août 2096"),
                       article().replace(REQUEST, REQUEST + "</p><p>" + REQUEST)):
            with self.subTest(source=source), self.assertRaises(SubmissionStatusError):
                ga.decision(source, *ga.selector(f"{SLUG}|{PERMIT}|{COMPANY}"))

    def test_bad_selectors_do_not_fetch(self):
        with patch.object(ga, "download") as get:
            for selection in ("https://example.test/x", f"../{SLUG}|{PERMIT}|{COMPANY}",
                              f"{SLUG}|G9-888|", f"{SLUG}|{PERMIT}|{COMPANY}|unrelated"):
                with self.assertRaises(ValueError):
                    ga.GabonMiningPermit().status(selection)
            get.assert_not_called()
