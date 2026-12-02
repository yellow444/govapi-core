import copy
import json
from pathlib import Path
import tempfile
import unittest
from urllib.parse import urlsplit

from service_directory import (OPERATIONS, bind_deferred_check_operations, country_list,
                               load_operation_evidence, service_directory, source_links)


class ServiceDirectoryTest(unittest.TestCase):
    def test_each_reviewed_jurisdiction_has_operations_and_client_or_pricing_evidence(self):
        directory = service_directory()
        countries = country_list(directory)["countries"]
        self.assertEqual(len(countries), 198)
        self.assertEqual(len({row["code"] for row in countries}), len(countries))
        for country in countries:
            with self.subTest(code=country["code"]):
                entry = directory[country["code"]]
                self.assertTrue(entry["services"] and entry["alternatives"])
                self.assertEqual(country["service_count"], len(entry["services"]))
                for service in entry["services"]:
                    check = service["deferred_check"]
                    self.assertTrue(check["role_and_access"] and check["instructions"])
                    urls = [link["url"] for link in service["sources"] + check["additional_sources"]]
                    self.assertEqual(len(urls), len(set(urls)))
                    self.assertTrue(all(urlsplit(url).scheme == "https" for url in urls))
                for route in entry["services"] + entry["alternatives"]:
                    self.assertTrue(route["sources"])
                    for link in route["sources"]:
                        self.assertEqual(urlsplit(link["url"]).scheme, "https")

    def test_cuba_tracker_and_czech_free_mailbox_keep_their_distinct_sources(self):
        directory = service_directory()
        cuba = next(s for s in directory["CUB"]["services"] if "civil registry" in s["name"])
        self.assertIn("PIN", cuba["status"])
        self.assertIn("certificaciones.minjus.gob.cu", " ".join(s["url"] for s in cuba["sources"]))
        self.assertIn("Datovka", " ".join(row["availability"] for row in directory["CZE"]["alternatives"]))

    def test_operator_check_matches_service_in_a_country_with_multiple_services(self):
        philippines = service_directory()["PHL"]["services"]
        invoice = next(s for s in philippines if "certification invoice" in s["name"])
        other = next(s for s in philippines if "merger" in s["name"])
        check = invoice["deferred_check"]
        self.assertIn("taxpayer", check["role_and_access"].lower())
        self.assertIn("invoice", check["instructions"].lower())
        self.assertNotEqual(check, other["deferred_check"])
        self.assertIn("https://github.com/yellow444/govapi-core/blob/main/docs/countries/ph/EIS_CERTIFICATION.md",
                      [link["url"] for link in invoice["sources"]])

    def test_operator_role_can_be_plain_text_and_queue_links_can_add_evidence(self):
        directory = service_directory()
        comoros, = directory["COM"]["services"]
        self.assertEqual(comoros["deferred_check"]["role_and_access"],
                         "Importer or authorized broker with a completed Moroni maritime import")
        self.assertIn("stamped exit declaration", comoros["deferred_check"]["instructions"])
        kuwait = next(s for s in directory["KWT"]["services"] if s["name"] == "CAIT developer gateway")
        self.assertIn("https://developer.api-non-prod.cait.gov.kw/index.php/get-started",
                      [link["url"] for link in kuwait["deferred_check"]["additional_sources"]])

    def test_prh_catalog_row_has_only_the_observed_public_status_evidence(self):
        finland = service_directory()["FIN"]["services"]
        prh = next(service for service in finland if service["name"] == "PRH Trade Register company status")
        self.assertIn("one exact corporate record matched", prh["status"])
        self.assertEqual([item["kind"] for item in prh["operations"]["status"]], ["public_read"])
        for operation in ("submission", "provider_event", "addressed_notice", "receipt", "local_observation"):
            self.assertEqual(prh["operations"][operation], [])
        self.assertIn("company status does not establish a filing receipt or delivery", prh["notification"])
        self.assertIn("Public reader or company representative", prh["access"])
        self.assertIn("Trade Register and Business ID status codes", prh["deferred_check"]["instructions"])

    def test_fsa_public_read_is_separate_from_fixtures_and_has_no_notice_claim(self):
        gb = service_directory()["GBR"]["services"]
        fsa = next(service for service in gb if service["name"] == "Food Standards Agency food hygiene ratings (FHRS/FHIS)")
        status = fsa["operations"]["status"]
        self.assertEqual([item["kind"] for item in status], ["source_only", "local_fixture", "public_read"])
        self.assertEqual(status[-1]["observed_at"], "2026-12-01T21:26:43Z")
        self.assertIn("NewRatingPending was false", status[-1]["environment"])
        self.assertIn("No individual notice", status[-1]["environment"])
        for operation in ("submission", "provider_event", "addressed_notice", "receipt", "local_observation"):
            self.assertEqual(fsa["operations"][operation], [])

    def test_rwanda_synthetic_vsdc_match_is_status_only_and_receipt_format_is_source_only(self):
        service = next(row for row in service_directory()["RWA"]["services"]
                       if row["name"] == "RRA EBM normal-sale VSDC receipt")
        operations = service["operations"]
        self.assertEqual(service["service_id"], "rwa-rra-vsdc-normal-sale-receipt")
        self.assertEqual([row["kind"] for row in operations["status"]], ["local_fixture"])
        self.assertEqual(operations["status"][0]["ref"], "tests/test_rwanda_vsdc.py")
        self.assertIn("synthetic Test-labelled", operations["status"][0]["environment"])
        self.assertIn("No RRA request", operations["status"][0]["environment"])
        self.assertEqual([row["kind"] for row in operations["receipt"]], ["source_only"])
        self.assertIn("no authentic operator-held receipt", operations["receipt"][0]["environment"])
        self.assertIn("no delivery or synchronization to RRA", operations["receipt"][0]["environment"])
        for operation in ("submission", "provider_event", "addressed_notice", "local_observation"):
            self.assertEqual(operations[operation], [])

    def test_relative_guides_preserve_fragments_and_unsafe_schemes_are_omitted(self):
        links = source_links("[Guide](cu/README.md#access) · [Other](javascript:evil) · [Private](https://secret@example.org)")
        self.assertEqual(links, [{"label": "Guide", "url": "https://github.com/yellow444/govapi-core/blob/main/docs/countries/cu/README.md#access"}])

    def test_typed_operation_evidence_is_additive_and_uses_explicit_service_mapping(self):
        directory = service_directory()
        self.assertEqual(sum(len(country["services"]) for country in directory.values()), 440)
        expected = {
            "DEU": ("FIT-Connect", "deu-fit-connect"),
            "POL": ("KSeF FA(3) invoice", "pol-ksef-fa3-invoice"),
            "LBN": ("PPA tender lot and contract signature", "lbn-ppa-tender-award-signature"),
            "KIR": ("CPU medium-value procurement award", "kir-cpu-medium-value-procurement-award"),
            "NIC": ("VUCEN Export System · CNRCST regulated-product permit linked to an export case", "nic-vucen-cnrcst-permit"),
            "TGO": ("SNCJ individual criminal-record extract (B3 or CJE)", "tgo-sncj-individual-criminal-record"),
            "MWI": ("MRA EIS electronic invoices", "mwi-mra-eis-electronic-invoices"),
            "BGD": ("BPPA contract award publication", "bgd-bppa-contract-award-publication"),
            "DNK": ("Folketinget resolution proposals", "dnk-folketinget-resolution-proposals"),
            "EST": ("Rahvaalgatus collective initiatives", "est-rahvaalgatus-collective-initiatives"),
            "FIN": ("Helsinki resident feedback", "fin-helsinki-resident-feedback"),
            "AUS": ("NSW Planning Portal development applications", "aus-nsw-planning-portal-da"),
            "NZL": ("Environment Canterbury resource consents", "nzl-environment-canterbury-consents"),
            "BIH": ("e-Nabavke public procurement", "bih-e-nabavke-award-notice"),
            "ISR": ("XPLAN / Israel Invoices", "isr-xplan-stage"),
            "LVA": ("BIS construction cases / e-adrese", "lva-bis-construction-case"),
            "LUX": ("Chamber of Deputies public petitions", "lux-chamber-petition-edition"),
            "NOR": ("Altinn Correspondence", "nor-altinn-correspondence-tt02"),
            "BGR": ("Secure Electronic Delivery System", "bgr-ssev-institutional-messages"),
            "BRN": ("Judiciary / National Single Window", "brn-court-of-appeal-judgments"),
            "CHE": ("Federal Assembly petitions / FOCBS e-dec Import", "che-federal-assembly-petitions"),
            "THA": ("Bangkok municipal procurement / DGA GDX", "tha-bangkok-municipal-award-date"),
            "ROU": ("ANAF RO e-Factura", "rou-anaf-efactura-test"),
            "UKR": ("Prozorro · formal tender or award complaint", "ukr-prozorro-formal-complaint"),
        }
        for code, (name, service_id) in expected.items():
            with self.subTest(code=code):
                service = next(row for row in directory[code]["services"] if row["name"] == name)
                self.assertEqual(service["service_id"], service_id)
                self.assertEqual(set(service["operations"]), set(OPERATIONS))
                self.assertTrue(service["deferred_check"]["role_and_access"])
                self.assertTrue(service["deferred_check"]["instructions"])
                self.assertTrue(all(isinstance(items, list) for items in service["operations"].values()))
                self.assertTrue({"name", "submission", "status", "notification", "access", "sources", "deferred_check"}.issubset(service))
        germany = next(s for s in directory["DEU"]["services"] if s["name"] == "FIT-Connect")
        self.assertEqual(germany["operations"]["submission"][0]["kind"], "provider_test")
        poland = next(s for s in directory["POL"]["services"] if s["name"] == "KSeF FA(3) invoice")
        self.assertEqual(poland["operations"]["receipt"][0]["kind"], "provider_test")
        self.assertEqual([item["observed_at"] for item in poland["operations"]["status"]], ["2026-11-29", "2026-11-30"])
        self.assertEqual(poland["operations"]["status"][0]["ref"], "docs/countries/pl/KSEF_TEST.md#core-pilot-evidence")
        self.assertEqual(poland["operations"]["status"][1]["ref"], "docs/countries/pl/KSEF_BUYER.md#evidence-and-meaning")
        self.assertEqual(poland["operations"]["receipt"][0]["ref"], "docs/countries/pl/KSEF_TEST.md#core-pilot-evidence")
        self.assertEqual([item["observed_at"] for item in poland["operations"]["local_observation"]], ["2026-11-29", "2026-11-30"])
        self.assertEqual(poland["operations"]["provider_event"], [])
        lebanon = next(s for s in directory["LBN"]["services"] if s["name"] == expected["LBN"][0])
        kiribati = next(s for s in directory["KIR"]["services"] if s["name"] == expected["KIR"][0])
        for service in (lebanon, kiribati):
            self.assertEqual(service["operations"]["local_observation"][0]["kind"], "local_fixture")
            self.assertTrue(all(item["kind"] != "provider_test" for items in service["operations"].values() for item in items))
        self.assertEqual(lebanon["operations"]["receipt"], [])
        self.assertEqual(lebanon["operations"]["addressed_notice"], [])
        nicaragua = next(s for s in directory["NIC"]["services"] if s["name"] == expected["NIC"][0])
        togo = next(s for s in directory["TGO"]["services"] if s["name"] == expected["TGO"][0])
        self.assertEqual(nicaragua["deferred_check"]["operations"], ["addressed_notice"])
        self.assertIn("registered mailbox and Avisos history for the approval notice",
                      nicaragua["deferred_check"]["instructions"])
        self.assertEqual(nicaragua["operations"]["addressed_notice"][0]["kind"], "source_only")
        self.assertNotIn("operations", togo["deferred_check"])
        for service in (nicaragua, togo):
            configured = [item for items in service["operations"].values() for item in items]
            self.assertTrue(configured)
            self.assertTrue(all(item["kind"] == "source_only" and item["observed_at"] == "2026-12-01" for item in configured))
            self.assertEqual(service["operations"]["provider_event"], [])
            self.assertEqual(service["operations"]["receipt"], [])
            self.assertEqual(service["operations"]["local_observation"], [])
        malawi = next(s for s in directory["MWI"]["services"] if s["name"] == expected["MWI"][0])
        self.assertEqual([item["kind"] for item in malawi["operations"]["status"]], ["source_only", "local_fixture"])
        self.assertIn("activated terminal", malawi["operations"]["status"][0]["environment"])
        self.assertIn("Synthetic saved response only", malawi["operations"]["status"][1]["environment"])
        self.assertEqual(malawi["operations"]["receipt"], [])
        self.assertEqual(malawi["operations"]["addressed_notice"], [])
        bangladesh = next(s for s in directory["BGD"]["services"] if s["name"] == expected["BGD"][0])
        self.assertEqual(bangladesh["operations"]["status"][0]["kind"], "source_only")
        self.assertIn("no direct HTTP", bangladesh["operations"]["status"][0]["environment"])
        self.assertEqual(bangladesh["operations"]["addressed_notice"], [])
        self.assertEqual(bangladesh["operations"]["receipt"], [])
        self.assertIsNone(bangladesh["operations"]["local_observation"][0]["observed_at"])
        kiribati = next(s for s in directory["KIR"]["services"] if s["name"] == expected["KIR"][0])
        self.assertEqual(kiribati["operations"]["status"][1]["kind"], "public_read")
        self.assertIn("no paired invitation", kiribati["operations"]["status"][1]["environment"])
        denmark = next(s for s in directory["DNK"]["services"] if s["name"] == expected["DNK"][0])
        estonia = next(s for s in directory["EST"]["services"] if s["name"] == expected["EST"][0])
        finland = next(s for s in directory["FIN"]["services"] if s["name"] == expected["FIN"][0])
        for service in (denmark, estonia, finland):
            self.assertEqual(service["operations"]["status"][0]["kind"], "public_read")
            self.assertEqual(service["operations"]["provider_event"], [])
            self.assertEqual(service["operations"]["addressed_notice"], [])
            self.assertEqual(service["operations"]["receipt"], [])
            self.assertEqual(service["operations"]["local_observation"], [])
        self.assertIn("HTTP 200", denmark["operations"]["status"][0]["environment"])
        self.assertIn("HTTP 200", estonia["operations"]["status"][0]["environment"])
        self.assertIn("HTTP 200", finland["operations"]["status"][0]["environment"])
        self.assertIn("Fremsat", denmark["operations"]["status"][0]["environment"])
        self.assertIn("Concluded", estonia["operations"]["status"][0]["environment"])
        self.assertIn("READY", finland["operations"]["status"][0]["environment"])
        self.assertEqual([service["operations"]["status"][0]["observed_at"] for service in (denmark, estonia, finland)],
                         ["2026-12-01"] * 3)
        self.assertEqual(denmark["operations"]["submission"], [])
        self.assertEqual(estonia["operations"]["submission"], [])
        self.assertEqual(finland["operations"]["submission"][0]["kind"], "source_only")
        brunei = next(s for s in directory["BRN"]["services"] if s["name"] == expected["BRN"][0])
        swiss = next(s for s in directory["CHE"]["services"] if s["name"] == expected["CHE"][0])
        for service in (brunei, swiss):
            self.assertEqual(service["operations"]["status"][0]["kind"], "public_read")
            self.assertEqual(service["operations"]["status"][0]["observed_at"], "2026-12-01")
            self.assertEqual(service["operations"]["provider_event"], [])
            self.assertEqual(service["operations"]["addressed_notice"], [])
            self.assertEqual(service["operations"]["receipt"], [])
            self.assertEqual(service["operations"]["local_observation"], [])
        self.assertIn("2026-11-10", brunei["operations"]["status"][0]["environment"])
        self.assertIn("not submitter delivery", swiss["operations"]["status"][0]["environment"])
        ukraine = next(s for s in directory["UKR"]["services"] if s["name"] == expected["UKR"][0])
        self.assertEqual([item["kind"] for item in ukraine["operations"]["status"]],
                         ["source_only", "local_fixture"])
        self.assertEqual([item["kind"] for item in ukraine["operations"]["provider_event"]],
                         ["source_only", "local_fixture"])
        self.assertEqual(ukraine["operations"]["addressed_notice"], [])
        self.assertEqual(ukraine["operations"]["receipt"], [])
        self.assertEqual(ukraine["operations"]["local_observation"], [])
        self.assertIn("no production complaint", ukraine["operations"]["status"][0]["environment"])
        self.assertIn("synthetic values only", ukraine["operations"]["provider_event"][1]["environment"])
        romania = next(s for s in directory["ROU"]["services"] if s["name"] == expected["ROU"][0])
        operations = romania["operations"]
        self.assertEqual(romania["service_id"], expected["ROU"][1])
        self.assertEqual([item["kind"] for item in operations["submission"]], ["source_only", "local_fixture"])
        self.assertEqual([item["kind"] for item in operations["status"]], ["source_only", "local_fixture"])
        self.assertIn("transport acknowledgement", operations["receipt"][0]["environment"])
        self.assertIn("not processing acceptance", operations["receipt"][0]["environment"])
        self.assertEqual([item["kind"] for item in operations["receipt"]], ["source_only"])
        self.assertEqual(operations["provider_event"], [])
        self.assertEqual(operations["addressed_notice"], [])
        self.assertEqual([item["kind"] for item in operations["local_observation"]], ["local_fixture"])
        thailand = next(s for s in directory["THA"]["services"] if s["name"] == expected["THA"][0])
        self.assertEqual(thailand["service_id"], expected["THA"][1])
        self.assertEqual(thailand["operations"]["status"][0]["kind"], "public_read")
        self.assertIn("BMA data retrieved 2026-10-14", thailand["operations"]["status"][0]["environment"])
        self.assertIn("not live status or recipient notice", thailand["operations"]["status"][0]["environment"])
        self.assertEqual(thailand["operations"]["provider_event"], [])
        self.assertEqual(thailand["operations"]["addressed_notice"], [])
        self.assertEqual(thailand["operations"]["receipt"], [])
        sidecar_path = Path(__file__).resolve().parents[1] / "docs/countries/OPERATION_EVIDENCE.json"
        sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
        sidecar_bindings = {
            (row["jurisdiction"], row["service_name"], row["service_id"])
            for row in sidecar["services"]
        }
        surfaced_bindings = {
            (code, service["name"], service["service_id"])
            for code, country in directory.items()
            for service in country["services"]
            if "operations" in service
        }
        self.assertEqual(surfaced_bindings, sidecar_bindings)
        altinn = next(s for s in directory["NOR"]["services"] if s["name"] == expected["NOR"][0])
        suomi = next(s for s in directory["FIN"]["services"] if s["name"] == "Suomi.fi Messages")
        bulgaria = next(s for s in directory["BGR"]["services"] if s["name"] == expected["BGR"][0])
        self.assertEqual(altinn["service_id"], expected["NOR"][1])
        self.assertEqual([item["kind"] for item in altinn["operations"]["addressed_notice"]], ["source_only"])
        self.assertIn("notificationcreated confirms only", altinn["operations"]["addressed_notice"][0]["environment"])
        self.assertIn("not a signed receipt", altinn["operations"]["receipt"][0]["environment"])
        self.assertEqual([item["kind"] for item in altinn["operations"]["provider_event"]], ["source_only", "local_fixture"])
        self.assertEqual(suomi["service_id"], "fin-suomi-fi-messages")
        self.assertEqual([item["kind"] for item in suomi["operations"]["receipt"]], ["source_only"])
        self.assertIn("only for verifiable service", suomi["operations"]["receipt"][0]["environment"])
        self.assertEqual(suomi["operations"]["addressed_notice"], [])
        self.assertEqual(bulgaria["service_id"], expected["BGR"][1])
        self.assertEqual(bulgaria["operations"]["addressed_notice"], [])
        self.assertEqual(bulgaria["operations"]["receipt"], [])
        self.assertIn("recipient opened", bulgaria["operations"]["status"][0]["environment"])
        self.assertEqual([item["kind"] for item in bulgaria["operations"]["status"]], ["source_only", "local_fixture"])
        self.assertEqual([item["kind"] for item in bulgaria["operations"]["provider_event"]],
                         ["source_only", "local_fixture"])
        self.assertEqual(bulgaria["operations"]["local_observation"][0]["kind"], "local_fixture")
        for service in (altinn, suomi, bulgaria):
            self.assertTrue(all(item["observed_at"] == "2026-12-01"
                                for items in service["operations"].values() for item in items))
            self.assertFalse(any(item["kind"] == "provider_test"
                                 for items in service["operations"].values() for item in items))
        self.assertNotIn("service_id", next(s for s in directory["CZE"]["services"]))

    def test_evidence_loader_rejects_duplicate_or_orphan_mapping_and_unknown_operation(self):
        base = json.loads(Path(__file__).resolve().parents[1].joinpath("docs/countries/OPERATION_EVIDENCE.json").read_text(encoding="utf-8"))
        cases = []
        duplicate = copy.deepcopy(base)
        duplicate["services"].append(copy.deepcopy(duplicate["services"][0]))
        cases.append((duplicate, "Duplicate operation-evidence mapping"))
        orphan = copy.deepcopy(base)
        orphan["services"][0]["jurisdiction"] = "ZZZ"
        cases.append((orphan, "no current operations row"))
        unknown = copy.deepcopy(base)
        unknown["services"][0]["operations"]["unexpected"] = []
        cases.append((unknown, "explicitly cover"))
        for payload, message in cases:
            with self.subTest(message=message):
                with tempfile.TemporaryDirectory() as directory:
                    path = Path(directory) / "evidence.json"
                    path.write_text(json.dumps(payload), encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, message):
                        load_operation_evidence(path)

    def test_deferred_check_binding_is_optional_explicit_and_preserves_existing_task(self):
        source = Path(__file__).resolve().parents[1] / "docs/countries/OPERATION_EVIDENCE.json"
        payload = json.loads(source.read_text(encoding="utf-8"))
        togo = next(row for row in payload["services"] if row["jurisdiction"] == "TGO")
        original_operations = copy.deepcopy(togo["operations"])
        togo["deferred_check_operations"] = ["addressed_notice"]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "evidence.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            mapped = load_operation_evidence(path)[("TGO", togo["service_name"])]
        self.assertEqual(mapped["deferred_check_operations"], ["addressed_notice"])
        self.assertEqual(mapped["operations"], original_operations)

        check = service_directory()["TGO"]["services"]
        check = next(row["deferred_check"] for row in check if row["name"] == togo["service_name"])
        bound = bind_deferred_check_operations(check, mapped["deferred_check_operations"])
        self.assertEqual(bound["operations"], ["addressed_notice"])
        self.assertEqual(bound["role_and_access"], check["role_and_access"])
        self.assertEqual(bound["instructions"], check["instructions"])
        self.assertNotIn("operations", check)
        self.assertIs(bind_deferred_check_operations(check, []), check)

    def test_deferred_check_binding_rejects_unknown_duplicate_and_malformed_keys(self):
        source = Path(__file__).resolve().parents[1] / "docs/countries/OPERATION_EVIDENCE.json"
        cases = (["unknown_operation"], ["status", "status"], "status", [None])
        for binding in cases:
            payload = json.loads(source.read_text(encoding="utf-8"))
            payload["services"][0]["deferred_check_operations"] = binding
            with self.subTest(binding=binding), tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "evidence.json"
                path.write_text(json.dumps(payload), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "Invalid deferred-check operation keys"):
                    load_operation_evidence(path)

    def test_local_fixture_cannot_be_promoted_to_a_provider_receipt_or_notice(self):
        source = Path(__file__).resolve().parents[1] / "docs/countries/OPERATION_EVIDENCE.json"
        for operation in ("receipt", "addressed_notice"):
            for expected_error, update_operation in (("does not match its list", False), (f"cannot establish {operation}", True)):
                payload = json.loads(source.read_text(encoding="utf-8"))
                kiribati = next(row for row in payload["services"] if row["jurisdiction"] == "KIR")
                item = copy.deepcopy(kiribati["operations"]["local_observation"][0])
                if update_operation:
                    item["operation"] = operation
                kiribati["operations"][operation] = [item]
                with self.subTest(operation=operation, update_operation=update_operation), tempfile.TemporaryDirectory() as directory:
                    path = Path(directory) / "evidence.json"
                    path.write_text(json.dumps(payload), encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, expected_error):
                        load_operation_evidence(path)
