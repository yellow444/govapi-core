import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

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

    def test_live_ocid_and_watch(self):
        config = self.path.with_name("status.json")
        config.write_text(json.dumps({"za": {"purchase": self.row["ocid"]}}))
        provider = ProviderStatuses(config, {"za": {"status_adapter": "etenders-monthly"}})
        self.row["tender"]["status"] = ""
        self.row["awards"][0].update(value={}, suppliers=[{"id": "09", "name": "Supplier"}])
        with patch("adapters.south_african_procurement.read_release", return_value=self.row) as read:
            result = provider.status("za", "purchase")
            self.assertEqual(result["state"], "Status not published")
            self.assertEqual(result["awards"][0]["suppliers"], [{"id": "09", "name": "Supplier"}])
            self.assertEqual(provider.status("za", "purchase", watch=True)["awards"], result["awards"])
            read.assert_called_with(self.row["ocid"])
            self.row["tender"]["id"] = "2"
            with self.assertRaises(ProviderStatusError):
                provider.status("za", "purchase")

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

    def test_contract_comparison_and_filter(self):
        contract = {"id": "4", "awardID": "2", "status": "active", "value": {"amount": 12.35, "currency": "ZAR"},
                    "dateSigned": "2026-07-30T00:00:00Z", "period": {"startDate": "0001-01-01T00:00:00Z"}}
        self.row["contracts"] = [contract, contract, {**contract, "id": "5", "awardID": "8"}]
        self.write(self.row, self.row)
        result = self.provider.status("za", "purchase")["contracts"]
        self.assertEqual([c["amount_comparison"] for c in result], ["match", "award_missing"])
        self.assertIsNone(result[0]["start_date"])
        self.assertEqual(result[0]["date_signed"], contract["dateSigned"])
        self.assertEqual(self.provider.status("za", "decision")["contracts"], result[:1])
        for value, comparison in [({"amount": 0, "currency": "ZAR"}, "mismatch"),
                                  ({"amount": 12.35, "currency": "USD"}, "currency_mismatch"),
                                  ({}, "amount_missing")]:
            contract["value"] = value
            self.write(self.row)
            self.assertEqual(self.provider.status("za", "decision")["contracts"][0]["amount_comparison"], comparison)
        self.row["contracts"].append({**contract, "status": "cancelled"})
        self.write(self.row)
        with self.assertRaisesRegex(ProviderStatusError, "Conflicting entries"):
            self.provider.status("za", "purchase")

    def test_conflicts_and_missing_award(self):
        self.write(self.row, {**self.row, "tender": {"id": "1", "status": "cancelled"}})
        with self.assertRaisesRegex(ProviderStatusError, "Conflicting releases"):
            self.provider.status("za", "purchase")
        self.write({**self.row, "awards": []})
        self.assertEqual(self.provider.status("za", "purchase")["awards"], [])
        self.assertEqual(self.provider.status("za", "purchase")["contracts"], [])
        with self.assertRaises(ProviderStatusError):
            self.provider.status("za", "decision")
        self.write({**self.row, "ocid": "ocds-9t57fa-2"})
        with self.assertRaises(ProviderStatusError):
            self.provider.status("za", "purchase")
