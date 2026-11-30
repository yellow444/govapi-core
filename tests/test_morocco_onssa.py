from datetime import date
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from adapters.morocco_onssa import (NEW_HEADER, OLD_HEADER, ONSSA_APPROVAL, ONSSA_SUSPENDED, MoroccoApproval,
                                    edition_date, permit_binding, selected_row)
from adapters.submission_status import SubmissionStatusError
from public_case_watch import status_code
from serve import BellExport


NUMBER = "DEMO.9999.8888.77"
NAME = "Fictional Plant Operator"
ACTIVITY = "Synthetic processing activity"
OLDER = ["Example region", "Example service", NAME, "Private location", ACTIVITY, NUMBER, "06/05/2099", "Agrément", "Délivrée"]
NEWER = [*OLDER[:2], "Example province", *OLDER[2:-1]]
REF = "|".join(("/wp-content/uploads/2099/05/example-agrees.pdf", "a" * 64, NUMBER, NAME, ACTIVITY))


class OnssaApprovalTests(unittest.TestCase):
    def test_reads_listed_and_suspended_for_exact_activity(self):
        self.assertEqual(selected_row(NEW_HEADER, [NEWER], NUMBER, NAME, ACTIVITY), (ONSSA_APPROVAL, date(2099, 5, 6)))
        self.assertEqual(selected_row(OLD_HEADER, [OLDER], NUMBER, NAME, ACTIVITY), (ONSSA_APPROVAL, date(2099, 5, 6)))
        self.assertEqual(selected_row(OLD_HEADER, [[*OLDER[:-1], "Suspendue"]], NUMBER, NAME, ACTIVITY),
                         (ONSSA_SUSPENDED, date(2099, 5, 6)))
        for rows, number, owner, activity in [
            ([OLDER, OLDER], NUMBER, NAME, ACTIVITY), ([OLDER], NUMBER, NAME, "Other activity"),
            ([OLDER], NUMBER, "Other operator", ACTIVITY), ([OLDER], "DEMO.0000.0000.00", NAME, ACTIVITY),
            ([[*OLDER[:-1], "Retirée"]], NUMBER, NAME, ACTIVITY), ([[*OLDER[:-2], "Autorisation", "Délivrée"]], NUMBER, NAME, ACTIVITY),
        ]:
            with self.subTest(number=number, owner=owner, activity=activity), self.assertRaises(SubmissionStatusError):
                selected_row(OLD_HEADER, rows, number, owner, activity)

    def test_edition_dates_and_other_register(self):
        title = "Liste des établissements et entreprises agréés"
        self.assertEqual(edition_date([title, "Situation du 31 décembre 2099"]), date(2099, 12, 31))
        self.assertEqual(edition_date([title+" sur le plan sanitaire", "Situation jusqu'au 30/06/2099"]), date(2099, 6, 30))
        with self.assertRaises(SubmissionStatusError):
            edition_date([title.replace("agréés", "autorisés"), "Situation du 31 décembre 2099"])

    def test_certificate_verified_route_and_changed_content(self):
        with patch("adapters.morocco_onssa.download_decision_pdf", return_value=b"%PDF-changed") as fetch:
            with self.assertRaises(SubmissionStatusError):
                MoroccoApproval().status(REF)
            fetch.assert_called_once_with("www.onssa.gov.ma", REF.split("|", 1)[0], "ONSSA")
            for path in ("https://example.invalid/file.pdf", "/wp-content/uploads/2099/05/../agrees.pdf"):
                with self.assertRaises(ValueError):
                    MoroccoApproval().status(path + "|" + REF.split("|", 1)[1])
            self.assertEqual(fetch.call_count, 1)

    def test_archive_matches_local_record_and_state(self):
        alias = "my-approval"
        feed = {"schema": 1, "country": "ma", "environment": "prod", "organization": "local-office",
                "case_binding": [alias, permit_binding(REF, ONSSA_APPROVAL)], "items": []}
        def item(state):
            return {"id": f"watch:{alias}:{status_code(state)}", "subject": f"{alias} · {state}",
                    "received_at": "2099-12-31T18:00:00+00:00"}
        with TemporaryDirectory() as directory:
            path = Path(directory, "archive.json")
            def configured(ref, state):
                path.write_text(json.dumps({**feed, "items": [item(state)]}), encoding="utf-8")
                return BellExport(path, ma_provider=(None, None, None, {alias: ref}))
            self.assertEqual(configured(REF, ONSSA_APPROVAL).country, "ma")
            for ref,state in [(REF + " revised", ONSSA_APPROVAL), (REF, ONSSA_SUSPENDED)]:
                with self.assertRaises(ValueError):
                    configured(ref, state)
