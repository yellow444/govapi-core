import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from adapters.burkina_sfe import DETAIL, HOST, LIST, SoftwareApproval, binding, selector
from adapters.submission_status import SubmissionStatusError
from public_case_watch import BF_APPROVED
from serve import BellExport


CASE = "DOS-SFE-2098-000000001"
CERT = "CERT-0F000001"
ISF = "FAK-MDL-01"
VERSION = "2.3"
HOLDER = "Example publisher"
DAY = "2098-02-11"
STAMP = DAY + "T00:00:00Z"
REF = "|".join(("sfe", CASE, CERT, ISF, VERSION, HOLDER, DAY))
ROW = {"type_produit": "SFE", "numero_attestation": CERT, "isf": ISF, "raison_sociale": HOLDER,
       "logiciel_homologue": "Example product (v2.3)", "date_homologation": STAMP}
DOSSIER = {"numero": CASE, "type_produit": "SFE", "statut": "HOMOLOGUE", "detenteur": HOLDER,
           "nom_produit": ISF, "version_produit": VERSION, "date_homologation": STAMP}


class BurkinaSoftwareTests(TestCase):
    def read(self, listing=None, decision=None, ref=REF):
        listing = {"items": [dict(ROW)], "total": 1} if listing is None else listing
        detail = {"code": CERT, "dossier": dict(DOSSIER)} if decision is None else decision
        with patch("adapters.burkina_sfe.public_json", side_effect=[{"ok": True, "data": listing}, {"ok": True, "data": detail}]) as remote:
            result = SoftwareApproval().status(ref)
            self.assertEqual([c.args for c in remote.call_args_list], [(HOST, LIST), (HOST, DETAIL + "?code=" + CERT)])
        return result

    def test_exact_application_returns_decision_date_only(self):
        result = self.read()
        self.assertEqual((result["approval_date"], result["retrieval"], result["events"]), (DAY, "live", []))
        for value in (CASE, CERT, ISF, VERSION, HOLDER):
            self.assertNotIn(value, str(result))

    def test_wrong_role_duplicate_incomplete_and_local_device_replies_are_refused(self):
        for listing in ({"items": [], "total": 0}, {"items": [ROW], "total": 2}, {"items": [ROW, ROW], "total": 2},
                        {"items": [dict(ROW, type_produit="SECeF")], "total": 1},
                        {"items": [dict(ROW, logiciel_homologue="Example product (v2.4)")], "total": 1},
                        {"items": [dict(ROW, raison_sociale="Other publisher")], "total": 1},
                        {"items": [dict(ROW, isf=ISF + "X")], "total": 1}):
            with self.subTest(listing=listing), self.assertRaises(SubmissionStatusError):
                self.read(listing)
        with patch("adapters.burkina_sfe.public_json", return_value={"qr_code": "stub", "security_code": "example"}):
            with self.assertRaises(SubmissionStatusError):
                SoftwareApproval().status(REF)

    def test_mismatched_application_and_certificate_cannot_be_substituted(self):
        for field, value in (("numero", "DOS-SFE-2098-000000002"), ("type_produit", "SECeF"), ("statut", "SUSPENDU"),
                             ("nom_produit", "FAK-OTH-01"), ("version_produit", "2.2"),
                             ("date_homologation", "2098-02-12T00:00:00Z"), ("detenteur", "Other holder")):
            with self.subTest(field=field), self.assertRaises(SubmissionStatusError):
                self.read(decision={"code": CERT, "dossier": {**DOSSIER, field: value}})
        with self.assertRaises(SubmissionStatusError):
            self.read(decision={"code":"CERT-0F000002", "dossier":DOSSIER})
        with self.assertRaises(SubmissionStatusError):
            self.read(ref=REF.replace(DAY,"2098-02-12"))
        with self.assertRaises(ValueError):
            selector(REF.replace(CERT, CERT + "/other"))
        with self.assertRaises(ValueError):
            selector(REF.replace(DAY,"2098-02-30"))

    def test_reopens_only_the_selected_application_without_a_live_read(self):
        alias = "my-software"
        item = {"id": f"dgi-sfe:{alias}:{DAY}", "subject": f"{alias} · {BF_APPROVED}", "received_at": "2098-02-13T16:01:00+00:00"}
        feed = {"schema": 1, "country": "bf", "organization": "office", "environment": "prod",
                "case_binding": [alias, binding(REF)], "items": [item]}
        provider = (None, None, None, {alias: REF})
        with TemporaryDirectory() as d:
            path = Path(d) / "feed.json"
            path.write_text(json.dumps(feed))
            self.assertEqual(BellExport(path, bf_provider=provider).read()["items"], [item])
            for bad in ({**feed, "environment": "test"}, {**feed, "case_binding": [alias, "a" * 64]},
                        {**feed, "items": [{**item, "id": f"dgi-sfe:{alias}:2098-02-14"}]}):
                path.write_text(json.dumps(bad))
                with self.assertRaises(ValueError):
                    BellExport(path, bf_provider=provider)
