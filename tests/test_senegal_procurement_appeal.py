import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from adapters.senegal_procurement_appeal import SenegalProcurementAppeal, binding, decision_status, selector
from adapters.submission_status import SubmissionStatusError
from public_case_watch import SN_OUTCOME, SN_SOURCE, SN_URL, sn_observation
from serve import BellExport

DIGEST = "b" * 64
NUMBER, INCOMING, NAME = "999", "0812", "Société Exemple"
FILING, DECISION = "2099-03-16", "2099-04-04"
CASE = (NUMBER, INCOMING, NAME, FILING, DECISION)
REFERENCE = "|".join((DIGEST, *CASE))
COVER = f"Décision N°{NUMBER}/ARCOP/CRD/DEF du 4 avril 2099 du Comité de règlement des différends statuant sur le recours de la {NAME} contestant la procédure."
FACTS = f"Par lettre reçue le 16 mars 2099 au service courrier de l’AR COP sous le numéro {INCOMING}, la {NAME} a saisi le Comité."
ORDER = ("PAR CES MOTIFS : 1. constate que le recours a été introduit avant le délai ; "
         "2. en conséquence, déclare le recours contentieux irrecevable ; "
         "3. ordonne la confiscation de la consignation versée ; "
         "4. dit que le directeur général doit notifier cette décision aux parties.")
PAGES = (COVER, FACTS, ORDER)


class SenegalAppealTests(TestCase):
    def test_receipt_and_dated_disposition_for_selected_bidder(self):
        result = decision_status(PAGES, *CASE)
        self.assertEqual(result, {"state": SN_OUTCOME, "source": SN_SOURCE, "filing_received_on": FILING,
                                  "decision_date": DECISION, "retrieval": "operator-saved", "events": []})
        self.assertNotEqual(binding(REFERENCE), binding(REFERENCE.replace(NAME, "Exemple SARL")))

    def test_exact_identity_and_procedural_dates(self):
        for changed in (
            (COVER.replace(NUMBER, "0999"), FACTS, ORDER), (COVER, FACTS.replace(INCOMING, "812"), ORDER),
            (COVER.replace(NAME, "Other"), FACTS, ORDER), (COVER, FACTS.replace(NAME, NAME + " SA"), ORDER),
            (COVER.replace("4 avril", "1 avril"), FACTS, ORDER), (COVER, FACTS.replace("16 mars", "17 mars"), ORDER),
            (COVER.replace("4 avril", "32 avril"), FACTS, ORDER), (COVER, FACTS + " " + FACTS, ORDER),
            (COVER + " " + COVER, FACTS, ORDER), (COVER, FACTS, ORDER, ""),
        ):
            with self.subTest(), self.assertRaises(SubmissionStatusError):
                decision_status(changed, *CASE)

    def test_only_the_operative_unambiguous_finding_is_accepted(self):
        alternative = ORDER.replace("irrecevable", "recevable")
        for pages in (
            (COVER, FACTS, alternative), (COVER, FACTS + ORDER, alternative),
            (COVER, FACTS, ORDER.replace("PAR CES MOTIFS :", "Le requérant demande :")),
            (COVER, FACTS, ORDER + " 5. déclare le recours recevable ;"),
            (COVER, FACTS, ORDER.replace("consignation versée", "consignation versée et accueille le recours")),
            (COVER, FACTS, ORDER.replace("notifier", "transcrire")),
        ):
            with self.subTest(), self.assertRaises(SubmissionStatusError):
                decision_status(pages, *CASE)

    def test_digest_and_date_validation(self):
        for invalid in ("../case|" + "|".join(CASE), REFERENCE + "|extra",
                        REFERENCE.replace(NAME, "A\nB"), REFERENCE.replace(FILING, "2099-05-01"),
                        REFERENCE.replace(DECISION, "2099-04-31")):
            with self.subTest(), self.assertRaises(ValueError):
                selector(invalid)
        with self.assertRaises(ValueError):
            sn_observation(FILING + "x" + DECISION)
        with TemporaryDirectory() as private:
            reader = SenegalProcurementAppeal(private)
            with self.assertRaises(SubmissionStatusError):
                reader.status(REFERENCE)
            (Path(private) / (DIGEST + ".pdf")).write_bytes(b"%PDF-incorrect")
            with self.assertRaisesRegex(SubmissionStatusError, "pinned original"):
                reader.status(REFERENCE)
            broken = b"%PDF-1.7\ntruncated"
            digest = sha256(broken).hexdigest()
            (Path(private) / (digest + ".pdf")).write_bytes(broken)
            with self.assertRaises(SubmissionStatusError):
                reader.status(REFERENCE.replace(DIGEST, digest))

    def test_restart_reconstructs_only_the_selected_appeal(self):
        with TemporaryDirectory() as private:
            provider = (SenegalProcurementAppeal(private), None, "", {"my-appeal": REFERENCE})
            path = Path(private) / "feed.json"
            item = {"id": f"arcop-appeal:my-appeal:{FILING}.{DECISION}",
                    "subject": f"my-appeal · {SN_OUTCOME}", "received_at": "2099-04-05T10:00:00+00:00"}
            feed = {"schema": 1, "country": "sn", "organization": "office", "environment": "prod",
                    "source": SN_SOURCE, "source_url": SN_URL, "case_binding": ["my-appeal", binding(REFERENCE)]}
            path.write_text(json.dumps({**feed, "items": [item]}), encoding="utf-8")
            self.assertEqual(BellExport(path, sn_provider=provider).read()["items"], [item])
            with self.assertRaises(ValueError):
                BellExport(path)
            for change in ({"subject": "Appeal upheld"}, {"id": item["id"].replace(FILING, DECISION)},
                           {"id": item["id"].replace(DECISION, "2099-04-03")},
                           {"id": item["id"].replace("my-appeal", "some-appeal")}):
                path.write_text(json.dumps({**feed, "items": [{**item, **change}]}), encoding="utf-8")
                with self.subTest(), self.assertRaises(ValueError):
                    BellExport(path, sn_provider=provider)
