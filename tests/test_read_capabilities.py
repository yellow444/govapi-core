from types import SimpleNamespace
import unittest

from adapters.public_cases import EXAMPLE, EXAMPLE_ALIAS
from serve import read_capabilities


class ReadCapabilitiesTest(unittest.TestCase):
    def test_only_active_reads_and_the_builtin_public_alias_leave_core(self):
        providers = {
            "ee": (None, None, None, {EXAMPLE_ALIAS: EXAMPLE, "private-alias": "private-case"}),
            "be": (None, None, None, {EXAMPLE_ALIAS: "private-case"}),
        }
        server = SimpleNamespace(
            plugins=dict.fromkeys(["pl", "ee", "be", "gb", "de"]),
            provider_statuses=SimpleNamespace(providers=providers),
            fit_connect=None, ksef_test=object(), vat_sandbox=None,
            vies=SimpleNamespace(production={}),
            fit_connect_bell=object(), bell_exports={"be": object()},
        )
        self.assertEqual(read_capabilities(server), {"countries": [
            {"country": "be", "tools": ["get_provider_status", "list_notifications"]},
            {"country": "de", "tools": ["list_notifications"]},
            {"country": "ee", "tools": ["get_provider_status"], "public_example": EXAMPLE_ALIAS},
            {"country": "gb", "tools": []},
            {"country": "pl", "tools": ["get_application_status"]},
        ]})
