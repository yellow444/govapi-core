import copy
from contextlib import redirect_stderr
from io import StringIO
import json
import sys
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "docs" / "project"))

from docs.project.report_operation_coverage import documentation_gap_rows, human_queue_rows, main, render, summarize  # noqa: E402
from service_directory import load_operation_evidence, service_directory  # noqa: E402


class OperationCoverageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = service_directory()
        cls.evidence = load_operation_evidence()

    def test_denominator_and_malawi_fixture_are_not_provider_test(self):
        summary = summarize(self.directory, self.evidence)
        self.assertEqual((summary["service_count"], summary["jurisdiction_count"]), (448, 198))
        mwi = self.evidence[("MWI", "MRA EIS electronic invoices")]["operations"]["status"]
        self.assertEqual({item["kind"] for item in mwi}, {"source_only", "local_fixture"})
        self.assertIn(("MWI", "MRA EIS electronic invoices"),
                      summary["operations"]["status"]["kind_services"]["local_fixture"])
        self.assertNotIn(("MWI", "MRA EIS electronic invoices"), summary["operations"]["status"]["kind_services"]["provider_test"])

    def test_sec_edgar_status_and_email_routes_are_source_only(self):
        key = ("USA", "SEC EDGAR filer submission status")
        operations = self.evidence[key]["operations"]
        self.assertEqual([item["kind"] for item in operations["status"]], ["source_only"])
        self.assertIsNone(operations["status"][0]["observed_at"])
        self.assertIn("route discrepancy", operations["status"][0]["environment"])
        self.assertIn("API-specific retention was not stated", operations["status"][0]["environment"])
        self.assertEqual([item["kind"] for item in operations["addressed_notice"]], ["source_only"])
        self.assertIsNone(operations["addressed_notice"][0]["observed_at"])
        self.assertIn("no message, delivery", operations["addressed_notice"][0]["environment"])
        self.assertEqual(operations["submission"], [])
        self.assertEqual(operations["provider_event"], [])
        self.assertEqual(operations["receipt"], [])
        self.assertEqual(operations["local_observation"], [])
        self.assertEqual(self.evidence[key]["service_id"], "usa-sec-edgar-filer-submission-status")
        queued = next(row for row in human_queue_rows(self.directory)
                      if row["code"] == "USA" and row["service"] == key[1])
        self.assertTrue(queued["task"])
        service = next(item for item in self.directory["USA"]["services"] if item["name"] == key[1])
        self.assertEqual(service["deferred_check"]["operations"], ["status", "addressed_notice"])

    def test_hmrc_gateway_receipt_is_documented_not_observed(self):
        operations = self.evidence[("GBR", "HMRC Making Tax Digital for VAT")]["operations"]
        self.assertEqual([item["kind"] for item in operations["receipt"]], ["source_only"])
        receipt = operations["receipt"][0]
        self.assertIn("Receipt-ID and Receipt-Timestamp", receipt["environment"])
        self.assertIn("do not prove a matched filing, payment, or delivery", receipt["environment"])
        self.assertIn("No HMRC receipt was observed or retained", receipt["environment"])
        self.assertEqual(receipt["independent_ref"],
                         "https://github.com/hmrc/vat-api/blob/main/resources/public/api/conf/1.0/application.yaml")
        self.assertEqual(operations["addressed_notice"], [])
        receipt_summary = summarize(self.directory, self.evidence)["operations"]["receipt"]
        service_key = ("GBR", "HMRC Making Tax Digital for VAT")
        self.assertIn(service_key, receipt_summary["kind_services"]["source_only"])
        self.assertNotIn(service_key, receipt_summary["kind_services"]["provider_test"])

    def test_kiribati_register_is_status_not_notice(self):
        status = self.evidence[("KIR", "CPU medium-value procurement award")]["operations"]
        self.assertTrue(status["status"])
        self.assertTrue(all(item["kind"] == "public_read" for item in status["status"]))
        self.assertTrue(any("2024 award register" in item["environment"] for item in status["status"]))
        self.assertEqual([item["kind"] for item in status["addressed_notice"]], ["source_only"])
        self.assertTrue(all("register" not in item["environment"].lower() for item in status["addressed_notice"]))

    def test_peru_sunat_cdr_mock_remains_local_status_evidence(self):
        peru = self.evidence[("PER", "SUNAT electronic billing, daily summary")]["operations"]
        self.assertEqual([item["kind"] for item in peru["status"]], ["local_fixture"])
        self.assertIn("not provider receipt evidence", peru["status"][0]["environment"])
        self.assertEqual(peru["submission"], [])
        self.assertEqual(peru["provider_event"], [])
        self.assertEqual(peru["addressed_notice"], [])
        self.assertEqual(peru["receipt"], [])
        self.assertEqual(peru["local_observation"], [])

    def test_san_marino_upte_read_is_publication_status_only(self):
        smr = self.evidence[("SMR", "UPTE land acquisition / TRIB invoices")]["operations"]
        self.assertEqual([item["kind"] for item in smr["status"]], ["public_read", "local_fixture"])
        self.assertEqual(smr["status"][0]["observed_at"], "2026-11-30")
        self.assertIn("not legal effect", smr["status"][0]["environment"])
        self.assertEqual(smr["submission"], [])
        self.assertEqual(smr["provider_event"], [])
        self.assertEqual(smr["addressed_notice"], [])
        self.assertEqual(smr["receipt"], [])
        self.assertEqual(smr["local_observation"], [])

    def test_liechtenstein_fma_report_read_keeps_edition_and_read_time_distinct(self):
        lie = self.evidence[("LIE", "FMA quarterly trustee-company licence changes")]["operations"]
        self.assertEqual([item["kind"] for item in lie["status"]], ["public_read", "local_fixture"])
        self.assertIsNone(lie["status"][0]["observed_at"])
        self.assertIn("edition date is not a read timestamp", lie["status"][0]["environment"])
        self.assertEqual(lie["submission"], [])
        self.assertEqual(lie["provider_event"], [])
        self.assertEqual(lie["addressed_notice"], [])
        self.assertEqual(lie["receipt"], [])
        self.assertEqual(lie["local_observation"], [])

    def test_singapore_gebiz_is_a_public_status_read_only(self):
        service_key = ("SGP", "Ministry of Finance · Government Procurement via GeBIZ")
        operations = self.evidence[service_key]["operations"]
        self.assertEqual([item["kind"] for item in operations["status"]], ["public_read"])
        read = operations["status"][0]
        self.assertEqual(read["observed_at"], "2026-12-01T19:32:53+00:00")
        self.assertIn("Awarded to Suppliers", read["environment"])
        self.assertIn("6/9/2021", read["environment"])
        self.assertIn("refresh time was unavailable", read["environment"])
        self.assertIn("Source and licence attribution were present", read["environment"])
        self.assertIn("events were empty", read["environment"])
        self.assertIn("not a provider TEST session", read["environment"])
        self.assertNotIn("ACR000ETT21000001", read["environment"])
        self.assertEqual(read["independent_ref"],
                         "https://data.gov.sg/datasets/d_acde1106003906a75c3fa052592f2fcb/view")
        self.assertEqual(operations["submission"], [])
        self.assertEqual(operations["provider_event"], [])
        self.assertEqual(operations["addressed_notice"], [])
        self.assertEqual(operations["receipt"], [])
        self.assertEqual(operations["local_observation"], [])
        summary = summarize(self.directory, self.evidence)["operations"]["status"]
        self.assertIn(service_key, summary["kind_services"]["public_read"])
        self.assertNotIn(service_key, summary["kind_services"]["provider_test"])

    def test_japan_mocked_notice_list_is_not_delivery_or_receipt(self):
        japan = self.evidence[("JPN", "e-Gov verification applications and notices")]["operations"]
        self.assertEqual([item["kind"] for item in japan["status"]], ["local_fixture"])
        self.assertEqual([item["kind"] for item in japan["provider_event"]], ["source_only", "local_fixture"])
        self.assertIn("notice-issuance metadata", japan["provider_event"][0]["environment"])
        self.assertIn("does not establish delivery or receipt", japan["provider_event"][1]["environment"])
        self.assertEqual(japan["submission"], [])
        self.assertEqual(japan["addressed_notice"], [])
        self.assertEqual(japan["receipt"], [])
        self.assertEqual(japan["local_observation"], [])

    def test_brussels_mock_date_is_not_personal_notice(self):
        belgium = self.evidence[("BEL", "Brussels OpenPermits / MyPermit Urban")]["operations"]
        self.assertEqual([item["kind"] for item in belgium["status"]], ["local_fixture"])
        self.assertIn("synthetic HTML", belgium["status"][0]["environment"])
        self.assertIn("does not establish personal notice or delivery", belgium["status"][0]["environment"])
        self.assertEqual(belgium["submission"], [])
        self.assertEqual(belgium["provider_event"], [])
        self.assertEqual(belgium["addressed_notice"], [])
        self.assertEqual(belgium["receipt"], [])
        self.assertEqual([item["kind"] for item in belgium["local_observation"]], ["public_read"])

    def test_barbados_public_status_and_fixture_do_not_claim_receipt_or_notice(self):
        barbados = self.evidence[("BRB", "Formal planning applications")]["operations"]
        self.assertEqual({item["kind"] for item in barbados["status"]}, {"public_read", "local_fixture"})
        public = next(item for item in barbados["status"] if item["kind"] == "public_read")
        fixture = next(item for item in barbados["status"] if item["kind"] == "local_fixture")
        self.assertIsNone(public["observed_at"])
        self.assertIn("guide does not state when", public["environment"])
        self.assertIn("dateReceived", public["environment"])
        self.assertEqual(fixture["observed_at"], "2026-12-01")
        self.assertIn("No provider request occurred", fixture["environment"])
        self.assertIn("application-received time", fixture["environment"])
        self.assertEqual(barbados["submission"], [])
        self.assertEqual(barbados["provider_event"], [])
        self.assertEqual(barbados["addressed_notice"], [])
        self.assertEqual(barbados["receipt"], [])
        self.assertEqual(barbados["local_observation"], [])

    def test_public_status_reads_are_counted_without_promoting_other_operations(self):
        summary = summarize(self.directory, self.evidence)
        sidecar_path = ROOT / "docs" / "countries" / "OPERATION_EVIDENCE.json"
        sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
        public_status_pairs = {
            (row["jurisdiction"], row["service_name"])
            for row in sidecar["services"]
            if any(item["kind"] == "public_read" for item in row["operations"]["status"])
        }
        previously_checked_countries = (
            "DNK", "EST", "FIN", "AUS", "NZL", "BIH", "ISR", "LVA", "LUX", "BRN",
            "CHE", "THA", "IDN", "TZA", "UGA",
        )
        previously_checked_pairs = {
            (code, service["name"])
            for code in previously_checked_countries
            for service in self.directory[code]["services"]
            if (mapped := self.evidence.get((code, service["name"])))
            and any(item["kind"] == "public_read" for item in mapped["operations"]["status"])
        }
        self.assertEqual(len(previously_checked_pairs), 16)
        for pair in previously_checked_pairs:
            mapped = self.evidence[pair]["operations"]
            self.assertEqual(mapped["addressed_notice"], [])
            self.assertEqual(mapped["receipt"], [])
        for pair in public_status_pairs:
            mapped = self.evidence[pair]["operations"]
            self.assertTrue(any(item["kind"] == "public_read" for item in mapped["status"]))

        status = summary["operations"]["status"]
        self.assertTrue(public_status_pairs.issubset(status["evidence_pairs"]))
        expected_status_pairs = {
            (row["jurisdiction"], row["service_name"])
            for row in sidecar["services"] if row["operations"]["status"]
        }
        self.assertEqual(status["evidence_pairs"], expected_status_pairs)
        self.assertEqual(status["kind_services"]["public_read"], public_status_pairs)
        catalog_pairs = {
            (code, service["name"])
            for code, country in self.directory.items()
            for service in country["services"]
        }
        self.assertEqual(status["unclassified_pairs"], len(catalog_pairs - expected_status_pairs))

    def test_slovak_fixture_and_ugandan_public_read_keep_event_and_notice_boundaries(self):
        sk = self.evidence[("SVK", "ÚPVS eDesk delivery notice")]["operations"]
        self.assertEqual([item["kind"] for item in sk["status"]], ["local_fixture"])
        self.assertEqual([item["kind"] for item in sk["provider_event"]], ["local_fixture"])
        self.assertIn("no provider event", sk["provider_event"][0]["environment"])
        self.assertEqual(sk["addressed_notice"], [])
        self.assertEqual(sk["receipt"], [])
        self.assertEqual(sk["local_observation"], [])

        ug = self.evidence[("UGA", "PPDA Appeals Tribunal procurement decisions")]["operations"]
        self.assertEqual([item["kind"] for item in ug["status"]], ["public_read"])
        self.assertEqual(ug["status"][0]["observed_at"], "2026-11-30")
        self.assertIn("for the 21 April 2026 decision only", ug["status"][0]["environment"])
        self.assertEqual(ug["provider_event"], [])
        self.assertEqual(ug["addressed_notice"], [])
        self.assertEqual(ug["receipt"], [])
        self.assertEqual(ug["local_observation"], [])

    def test_ivorian_synthetic_fne_archive_is_only_a_local_observation(self):
        ci = self.evidence[("CIV", "DGI FNE sales invoices")]["operations"]
        self.assertEqual([item["kind"] for item in ci["local_observation"]], ["local_fixture"])
        self.assertEqual(ci["local_observation"][0]["observed_at"], "2026-12-01")
        self.assertIn("No DGI traffic occurred", ci["local_observation"][0]["environment"])
        self.assertEqual(ci["submission"], [])
        self.assertEqual(ci["status"], [])
        self.assertEqual(ci["provider_event"], [])
        self.assertEqual(ci["addressed_notice"], [])
        self.assertEqual(ci["receipt"], [])

    def test_indonesia_public_status_and_hmrc_sandbox_fixture_stay_separate(self):
        idn = self.evidence[("IDN", "Central Java LaporGub public complaints")]["operations"]
        self.assertEqual([item["kind"] for item in idn["status"]], ["public_read"])
        self.assertIsNone(idn["status"][0]["observed_at"])
        self.assertIn("guide does not date those reads", idn["status"][0]["environment"])
        self.assertEqual(idn["provider_event"], [])
        self.assertEqual(idn["addressed_notice"], [])
        self.assertEqual(idn["receipt"], [])
        self.assertEqual(idn["local_observation"], [])

        gbr = self.evidence[("GBR", "HMRC Making Tax Digital for VAT")]["operations"]
        self.assertEqual({item["kind"] for item in gbr["submission"]}, {"source_only", "local_fixture"})
        self.assertEqual({item["kind"] for item in gbr["status"]}, {"source_only", "local_fixture"})
        self.assertEqual(gbr["provider_event"], [])
        self.assertEqual(gbr["addressed_notice"], [])
        self.assertEqual([item["kind"] for item in gbr["receipt"]], ["source_only"])
        self.assertIn("gateway submission response", gbr["receipt"][0]["environment"])
        self.assertIn("do not prove a matched filing, payment, or delivery", gbr["receipt"][0]["environment"])
        self.assertEqual(gbr["local_observation"], [])

    def test_tanzania_and_vietnam_status_rows_do_not_imply_receipt_or_notice(self):
        tza = self.evidence[("TZA", "PPAA procurement appeals")]["operations"]
        self.assertEqual({item["kind"] for item in tza["status"]}, {"public_read", "local_fixture"})
        self.assertEqual(tza["status"][0]["observed_at"], "2026-11-30")
        self.assertEqual(tza["provider_event"], [])
        self.assertEqual(tza["addressed_notice"], [])
        self.assertEqual(tza["receipt"], [])
        self.assertEqual(tza["local_observation"], [])

        vnm = self.evidence[("VNM", "Huế Hue-S municipal field reports")]["operations"]
        self.assertEqual({item["kind"] for item in vnm["status"]}, {"source_only", "local_fixture"})
        self.assertIsNone(vnm["status"][0]["observed_at"])
        self.assertIn("public publication scope only", vnm["status"][0]["environment"])
        self.assertEqual(vnm["provider_event"], [])
        self.assertEqual(vnm["addressed_notice"], [])
        self.assertEqual(vnm["receipt"], [])
        self.assertEqual(vnm["local_observation"], [])

    def test_romanian_upload_ack_and_bell_local_observation_are_distinct(self):
        key = ("ROU", "ANAF RO e-Factura")
        operations = self.evidence[key]["operations"]
        self.assertEqual([item["kind"] for item in operations["receipt"]], ["source_only"])
        self.assertIn("index_incarcare", operations["receipt"][0]["environment"])
        self.assertIn("not processing acceptance", operations["receipt"][0]["environment"])
        self.assertEqual(operations["provider_event"], [])
        self.assertEqual(operations["addressed_notice"], [])
        self.assertEqual([item["kind"] for item in operations["local_observation"]], ["local_fixture"])
        self.assertIn("local observation only", operations["local_observation"][0]["environment"])
        self.assertIn("not a provider event", operations["local_observation"][0]["environment"])
        summary = summarize(self.directory, self.evidence)["operations"]
        self.assertIn(key, summary["receipt"]["evidence_pairs"])
        self.assertIn(key, summary["local_observation"]["evidence_pairs"])
        self.assertNotIn(key, summary["provider_event"]["evidence_pairs"])

    def test_bosnia_provider_publication_date_is_not_an_addressed_notice(self):
        operations = self.evidence[("BIH", "e-Nabavke public procurement")]["operations"]
        self.assertEqual(operations["status"][0]["kind"], "public_read")
        self.assertEqual(operations["provider_event"][0]["kind"], "public_read")
        self.assertIn("Announced publication date", operations["provider_event"][0]["environment"])
        self.assertIn("no named recipient", operations["provider_event"][0]["environment"])
        self.assertEqual(operations["addressed_notice"], [])
        self.assertEqual(operations["receipt"], [])
        events = summarize(self.directory, self.evidence)["operations"]["provider_event"]
        bih_key = ("BIH", "e-Nabavke public procurement")
        self.assertIn(bih_key, events["evidence_pairs"])
        self.assertIn(bih_key, events["kind_services"]["public_read"])

    def test_duplicate_records_do_not_inflate_counts_and_omissions_are_unclassified(self):
        evidence = copy.deepcopy(self.evidence)
        mwi_key = ("MWI", "MRA EIS electronic invoices")
        mwi_fixture = copy.deepcopy(evidence[mwi_key]["operations"]["status"][1])
        evidence[mwi_key]["operations"]["status"].append(copy.deepcopy(mwi_fixture))
        bgd_key = ("BGD", "BPPA contract award publication")
        evidence[bgd_key]["operations"]["status"].append(mwi_fixture)
        directory = copy.deepcopy(self.directory)
        directory["ZZZ"] = {
            "country": "Fixtureland",
            "services": [{"name": "Unmapped fixture service", "deferred_check": {"role_and_access": "", "instructions": ""}}],
            "alternatives": [],
        }
        summary = summarize(directory, evidence)
        status = summary["operations"]["status"]
        self.assertTrue({mwi_key, bgd_key}.issubset(status["kind_services"]["local_fixture"]))
        relevant = {record for record in status["kind_records"]["local_fixture"]
                    if record[0] in {(mwi_key[0], evidence[mwi_key]["service_id"]),
                                     (bgd_key[0], evidence[bgd_key]["service_id"])}
                    }
        self.assertEqual(len(relevant), 2)
        baseline_unclassified = summarize(self.directory, self.evidence)["operations"]["status"]["unclassified_pairs"]
        self.assertEqual(status["unclassified_pairs"], baseline_unclassified + 1)

    def test_queue_discovery_is_complete_dynamic_and_bounded_by_default(self):
        first = render(self.directory, self.evidence)
        second = render(self.directory, self.evidence)
        self.assertEqual(first, second)
        self.assertIn("448 services** across **198 jurisdictions", first)
        self.assertIn("An empty or omitted mapping is **unclassified**", first)
        self.assertIn("Human queue rows with role and non-generic task text recorded:", first)
        self.assertNotIn("Nicaragua", first)

        rows = human_queue_rows(self.directory)
        nicaragua = [row for row in rows if row["code"] == "NIC"]
        self.assertEqual(len(nicaragua), 2)
        detailed = render(self.directory, self.evidence, show_queue=True)
        self.assertIn("Nicaragua (NIC)", detailed)
        for row in nicaragua:
            self.assertIn(row["task"], detailed)
        display_role = nicaragua[0]["role"].replace(" · ", ": ")
        self.assertIn(display_role, detailed)

    def test_generic_queue_placeholders_are_not_presented_as_complete(self):
        directory = copy.deepcopy(self.directory)
        for nic_service in directory["NIC"]["services"]:
            nic_service["deferred_check"]["role_and_access"] = "Unknown"
            nic_service["deferred_check"]["instructions"] = "TBD"
        self.assertNotIn("NIC", {row["code"] for row in human_queue_rows(directory)})
        self.assertNotIn("Nicaragua (NIC)", render(directory, self.evidence, show_queue=True))

    def test_legacy_gap_markers_keep_unknown_and_different_purpose_distinct(self):
        directory = {
            "ZZZ": {
                "country": "Fixtureland",
                "services": [
                    {
                        "name": "Exact markers",
                        "submission": "",
                        "status": "?",
                        "notification": "—",
                        "deferred_check": {"role_and_access": "Applicant", "instructions": "Check the filed case."},
                        "sources": [],
                    },
                    {
                        "name": "Policy prose is not a marker",
                        "submission": "Policy consultation only",
                        "status": "Published applicant status",
                        "notification": "Bell records first observation",
                        "deferred_check": {},
                        "sources": [],
                    },
                ],
            },
        }
        rows = documentation_gap_rows(directory)
        self.assertEqual([(row["field"], row["state"]) for row in rows], [
            ("notification", "different_purpose"),
            ("status", "unconfirmed"),
            ("submission", "unconfirmed"),
        ])
        report = render(directory, {}, show_gaps=True)
        self.assertIn("**Fixtureland (ZZZ) - Exact markers: unconfirmed.**", report)
        self.assertIn("**Fixtureland (ZZZ) - Exact markers: different purpose.**", report)
        self.assertNotIn("Policy prose is not a marker", report)
        self.assertIn("| notification or receipt | 0 | 1 |", report)
        self.assertLess(report.index("### submission"), report.index("### status"))
        self.assertLess(report.index("### status"), report.index("### notification or receipt"))
        self.assertIn("does not establish addressed notice, delivery or recipient opening", report)

    def test_bahrain_documented_status_is_not_reported_as_a_gap(self):
        gaps = documentation_gap_rows(self.directory)
        bahrain_status_gaps = [
            row for row in gaps if row["code"] == "BHR" and row["field"] == "status"
        ]
        self.assertEqual(bahrain_status_gaps, [])

    def test_gap_filters_only_limit_detailed_rows_not_global_metrics(self):
        filtered = render(
            self.directory, self.evidence, show_gaps=True,
            gap_country="AFG", gap_field="notification",
        )
        detail = filtered.split("## Legacy catalog gap markers", 1)[1]
        self.assertIn("448 services** across **198 jurisdictions", filtered)
        self.assertIn("Detail filter: country Afghanistan (AFG), field notification or receipt.", detail)
        self.assertIn("Afghanistan (AFG) - Interior Ministry passport / Afghan Post: unconfirmed", detail)
        self.assertNotIn("Andorra", detail)
        self.assertNotIn("### submission", detail)
        self.assertEqual(detail.count("- **"), 1)
        self.assertEqual(filtered, render(
            self.directory, self.evidence, show_gaps=True,
            gap_country="AFG", gap_field="notification",
        ))

        no_match = render(
            self.directory, self.evidence, show_gaps=True,
            gap_country="BHR", gap_field="status",
        )
        self.assertIn("Detail filter: country Bahrain (BHR), field status", no_match)
        self.assertIn("No exact gap marker is recorded for this selection.", no_match)
        self.assertIn("448 services** across **198 jurisdictions", no_match)

    def test_empty_country_filter_is_rejected_instead_of_broadening(self):
        cases = (
            (["--country="], "--country and --field require --show-gaps"),
            (["--show-gaps", "--country="], "--country must be a non-empty ISO3 catalog code"),
            (["--show-gaps", "--country", " \t"], "--country must be a non-empty ISO3 catalog code"),
        )
        for arguments, expected_error in cases:
            with self.subTest(arguments=arguments):
                stderr = StringIO()
                with redirect_stderr(stderr), self.assertRaises(SystemExit) as raised:
                    main(arguments)
                self.assertEqual(raised.exception.code, 2)
                self.assertIn(expected_error, stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
