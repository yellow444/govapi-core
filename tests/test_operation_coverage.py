import copy
import sys
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "docs" / "project"))

from docs.project.report_operation_coverage import render, summarize  # noqa: E402
from service_directory import load_operation_evidence, service_directory  # noqa: E402


class OperationCoverageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = service_directory()
        cls.evidence = load_operation_evidence()

    def test_denominator_and_malawi_fixture_are_not_provider_test(self):
        summary = summarize(self.directory, self.evidence)
        self.assertEqual((summary["service_count"], summary["jurisdiction_count"]), (435, 198))
        mwi = self.evidence[("MWI", "MRA EIS electronic invoices")]["operations"]["status"]
        self.assertEqual({item["kind"] for item in mwi}, {"source_only", "local_fixture"})
        self.assertEqual(summary["operations"]["status"]["kind_services"]["local_fixture"], {("MWI", "MRA EIS electronic invoices")})
        self.assertNotIn(("MWI", "MRA EIS electronic invoices"), summary["operations"]["status"]["kind_services"]["provider_test"])

    def test_kiribati_register_is_status_not_notice(self):
        status = self.evidence[("KIR", "CPU medium-value procurement award")]["operations"]
        self.assertTrue(any("2024 award register" in item["environment"] for item in status["status"]))
        self.assertTrue(all(item["kind"] != "public_read" for item in status["addressed_notice"]))
        self.assertTrue(all("register" not in item["environment"].lower() for item in status["addressed_notice"]))

    def test_duplicate_records_do_not_inflate_counts_and_omissions_are_unclassified(self):
        evidence = copy.deepcopy(self.evidence)
        key = ("MWI", "MRA EIS electronic invoices")
        evidence[key]["operations"]["status"].append(copy.deepcopy(evidence[key]["operations"]["status"][1]))
        directory = copy.deepcopy(self.directory)
        directory["ZZZ"] = {
            "country": "Fixtureland",
            "services": [{"name": "Unmapped fixture service", "deferred_check": {"role_and_access": "", "instructions": ""}}],
            "alternatives": [],
        }
        summary = summarize(directory, evidence)
        status = summary["operations"]["status"]
        self.assertEqual(status["kind_services"]["local_fixture"], {key})
        self.assertEqual(len(status["kind_records"]["local_fixture"]), 1)
        self.assertEqual(status["unclassified_pairs"], 428)

    def test_report_is_deterministic_and_labels_unclassified(self):
        first = render(self.directory, self.evidence)
        second = render(self.directory, self.evidence)
        self.assertEqual(first, second)
        self.assertIn("435 services** across **198 jurisdictions", first)
        self.assertIn("An empty or omitted mapping is **unclassified**", first)
        self.assertIn("Malawi - MRA EIS electronic invoices", first)


if __name__ == "__main__":
    unittest.main()
