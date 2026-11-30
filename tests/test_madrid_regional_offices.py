from types import SimpleNamespace
from unittest import TestCase

from madrid_regions import REGIONS, office_profile, regional_directory
from serve import read_capabilities
from service_directory import country_list, service_directory


class MadridRegionalOffices(TestCase):
    def test_public_directory_counts_three_services_without_country_duplicates(self):
        directory = service_directory()
        regional = regional_directory()["regional_services"]
        self.assertEqual(len(directory), 198)
        self.assertEqual([len(service["members"]) for service in regional], [17, 3, 27])
        ids = {service["id"] for service in regional}
        self.assertEqual(ids, {"madrid-oa", "madrid-bx", "madrid-em"})
        self.assertEqual(country_list(directory)["regional_services"], regional)
        self.assertEqual(directory["CMR"]["regional_service_ids"], ["madrid-oa"])
        self.assertEqual(directory["MLI"]["regional_service_ids"], ["madrid-oa"])
        self.assertEqual(directory["BEL"]["regional_service_ids"], ["madrid-bx", "madrid-em"])
        self.assertNotIn("regional_service_ids", directory["GBR"])

    def test_configured_regional_capabilities_use_office_keys_and_shared_archive(self):
        cases = {"oa": ["one-mark", "second-mark"], "bx": ["one-mark"], "em": ["one-mark"]}
        provider = SimpleNamespace(providers={}, mdex=None, madrid=SimpleNamespace(aliases=lambda office: cases.get(office)))
        server = SimpleNamespace(plugins={}, provider_statuses=provider, madrid_archives={("oa", "one-mark"): True},
                                 fit_connect=None, ksef_test=None, vat_sandbox=None)
        result = read_capabilities(server)
        self.assertEqual(result["countries"], [])
        details = {row["office"]: row["tools"] for row in result["regional_offices"]}
        self.assertEqual(details, {"oa": ["get_provider_status", "list_notifications"],
                                   "bx": ["get_provider_status"], "em": ["get_provider_status"]})
        for office in REGIONS:
            profile = office_profile(office)
            self.assertEqual(profile["id"], office)
            self.assertEqual(profile["scope"], "regional-office")
