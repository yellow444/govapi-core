import unittest
from urllib.parse import urlsplit

from service_directory import country_list, service_directory, source_links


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

    def test_relative_guides_preserve_fragments_and_unsafe_schemes_are_omitted(self):
        links = source_links("[Guide](cu/README.md#access) · [Other](javascript:evil) · [Private](https://secret@example.org)")
        self.assertEqual(links, [{"label": "Guide", "url": "https://github.com/yellow444/govapi-core/blob/main/docs/countries/cu/README.md#access"}])
