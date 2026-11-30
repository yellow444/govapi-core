import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from adapters.nigeria_greenbook import NigeriaGreenbook, registration_binding
from adapters.submission_status import SubmissionStatusError
from public_case_watch import GREENBOOK_ACTIVE, GREENBOOK_SOURCE, status_code
from serve import BellExport


RECORD = 988765
NUMBER = "TEST-LOCAL"
DAY = "2098-12-07"
REFERENCE = f"{RECORD}|{NUMBER}|{DAY}"
ROW = {"product_id": RECORD, "NAFDAC": NUMBER, "approval_date": DAY, "status": "Active",
       "product_category": {"name": "Drugs"}, "applicant": {"name": "Private applicant"}}


class NigeriaGreenbookTests(unittest.TestCase):
    def test_uses_the_public_registration_filter_and_returns_only_the_selected_outcome(self):
        payload = {"recordsFiltered": 1, "data": [ROW], "queries": ["internal field"]}
        with patch("adapters.nigeria_greenbook.public_json", return_value=payload) as get:
            self.assertEqual(NigeriaGreenbook().status(REFERENCE), {
                "state": GREENBOOK_ACTIVE, "approval_date": DAY, "source": GREENBOOK_SOURCE, "events": []})
        (host, path), options = get.call_args
        self.assertEqual(host, "greenbook.nafdac.gov.ng")
        query = parse_qs(urlsplit(path).query)
        self.assertEqual(query["columns[0][search][value]"], [NUMBER])
        self.assertEqual(query["length"], ["2"])
        self.assertEqual(options["extra_headers"], {"X-Requested-With": "XMLHttpRequest"})

    def test_foreign_identity_renewal_or_other_category_fails_closed(self):
        for change in ({"product_id": RECORD + 1}, {"NAFDAC": NUMBER + "A"},
                       {"approval_date": "2099-02-15"}, {"status": "Ongoing Renewal"},
                       {"status": "Unknown"}, {"product_category": {"name": "Food"}}):
            payload = {"recordsFiltered": 1, "data": [{**ROW, **change}]}
            with self.subTest(change=change), patch("adapters.nigeria_greenbook.public_json", return_value=payload):
                with self.assertRaises(SubmissionStatusError):
                    NigeriaGreenbook().status(REFERENCE)

    def test_empty_duplicate_or_provider_error_is_not_a_match(self):
        for payload in ({"recordsFiltered": 1, "data": []}, {"recordsFiltered": 2, "data": [ROW, ROW]},
                        {"recordsFiltered": True, "data": [ROW]}, {"recordsFiltered": 1, "data": [ROW], "error": "unavailable"}):
            with patch("adapters.nigeria_greenbook.public_json", return_value=payload):
                with self.assertRaises(SubmissionStatusError):
                    NigeriaGreenbook().status(REFERENCE)

    def test_invalid_reference_never_queries_the_provider(self):
        for reference in (NUMBER, REFERENCE.replace(DAY, "2098-02-30"), REFERENCE + "&other=1"):
            with patch("adapters.nigeria_greenbook.public_json") as get, self.assertRaises(ValueError):
                NigeriaGreenbook().status(reference)
            get.assert_not_called()

    def test_connected_archive_rejects_a_rebound_alias_and_missing_binding(self):
        alias = "my-registration"
        binding = registration_binding(REFERENCE)
        item = {"id": f"watch:{alias}:{status_code(GREENBOOK_ACTIVE)}", "subject": f"{alias} · {GREENBOOK_ACTIVE}",
                "received_at": "2099-01-01T10:00:00+00:00"}
        feed = {"schema": 1, "country": "ng", "environment": "prod", "organization": "local-office",
                "case_binding": [alias, binding], "items": [item]}
        with TemporaryDirectory() as directory:
            path = Path(directory) / "feed.json"
            path.write_text(json.dumps(feed), encoding="utf-8")
            configured = (None, None, None, {alias: REFERENCE})
            archive = BellExport(path, ng_provider=configured)
            self.assertNotIn("case_binding", archive.read())
            wrong = (None, None, None, {alias: REFERENCE.replace(DAY, "2099-02-17")})
            with self.assertRaises(ValueError):
                BellExport(path, ng_provider=wrong)
            del feed["case_binding"]
            path.write_text(json.dumps(feed), encoding="utf-8")
            with self.assertRaises(ValueError):
                archive.read()
