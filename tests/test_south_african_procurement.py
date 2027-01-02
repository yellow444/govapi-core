import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adapters.provider_status import ProviderStatuses, ProviderStatusError


class TreasuryTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.path = root / "01072026.json"
        config = root / "status.json"
        config.write_text(json.dumps({"za": {"purchase": "01072026.json:1", "decision": "01072026.json:1:2"}}))
        self.provider = ProviderStatuses(config, {"za": {"status_adapter": "etenders-monthly"}})
        self.row = {"ocid": "ocds-9t57fa-1", "tag": ["compiled"],
                    "tender": {"id": "1", "status": "active", "tenderPeriod": {"endDate": "2026-07-29T11:00:00Z"}},
                    "awards": [{"id": "2", "status": "active", "value": {"amount": 12.35, "currency": "ZAR"}}]}

    def write(self, *rows):
        source = "https://data.etenders.gov.za/"
        self.path.write_text(json.dumps({"Version": "1.1", "Publisher": {"Name": "National Treasury (South Africa)",
                                          "Uri": source}, "License": "https://opendatacommons.org/licenses/pddl/1-0/",
                                          "PublicationPolicy": source + "/Home/LearnMore", "Releases": rows}))

    def test_duplicates_and_award_selection(self):
        self.row["awards"].append({"id": "3", "status": "pending"})
        self.write(self.row, self.row, self.row)
        result = self.provider.status("za", "purchase")
        self.assertEqual(result["state"], "active")
        self.assertEqual(result["submission_deadline"], "2026-07-29T11:00:00Z")
        self.assertIsNone(result["submission_start"])
        self.assertEqual(len(result["awards"]), 2)
        self.assertEqual(self.provider.status("za", "decision")["awards"],
                         [{"id": "2", "status": "active", "amount": "12.35", "currency": "ZAR"}])

    def test_conflicts_and_missing_award(self):
        self.write(self.row, {**self.row, "tender": {"id": "1", "status": "cancelled"}})
        with self.assertRaisesRegex(ProviderStatusError, "Conflicting releases"):
            self.provider.status("za", "purchase")
        self.write({**self.row, "awards": []})
        self.assertEqual(self.provider.status("za", "purchase")["awards"], [])
        with self.assertRaises(ProviderStatusError):
            self.provider.status("za", "decision")
        self.write({**self.row, "ocid": "ocds-9t57fa-2"})
        with self.assertRaises(ProviderStatusError):
            self.provider.status("za", "purchase")
