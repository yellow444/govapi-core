import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from adapters.eu_vies import ISSUERS, SOAP, VIES, Vies, ViesUnavailable, verification


def reply(issuer="DE", number="100", valid="true"):
    root = ET.Element(SOAP + "Envelope")
    response = ET.SubElement(ET.SubElement(root, SOAP + "Body"), VIES + "checkVatResponse")
    for key, value in (("countryCode", issuer), ("vatNumber", number), ("requestDate", "2024-06-11+02:00"),
                       ("valid", valid), ("name", "Fictional Trader"), ("address", "Private address")):
        ET.SubElement(response, VIES + key).text = value
    return root, response


class ViesTest(unittest.TestCase):
    def setUp(self):
        private = tempfile.TemporaryDirectory()
        self.addCleanup(private.cleanup)
        self.path = Path(private.name) / "partners.json"

    def test_selects_loaded_profiles_and_uses_shared_official_examples(self):
        client = Vies(None, ["de", "gb", "gr", "us"])
        self.assertEqual(len(ISSUERS), 28)
        for country, issuer in (("gb", "XI"), ("gr", "EL"), ("de", "DE")):
            for alias, number, expected in (("test-valid", "100", True), ("test-invalid", "200", False)):
                root, _ = reply(issuer, number, str(expected).lower())
                with patch("adapters.eu_vies._request", return_value=(200, ET.tostring(root))) as remote:
                    result = client.check(country, alias)
                    remote.assert_called_once_with("test", issuer, number)
                self.assertEqual(result["valid"], expected)
                self.assertEqual(result["checked_on"], "2024-06-11")
                self.assertEqual(result["environment"], "test")
                self.assertEqual(set(result), {"issuer", "environment", "valid", "checked_on", "source", "source_url"})
        with self.assertRaises(KeyError):
            client.check("us", "test-valid")
        with self.assertRaises(KeyError):
            client.check("de", "unknown")

    def test_production_only_uses_local_counterparty_and_fixed_environment(self):
        self.path.write_text(json.dumps({"ie": {"buyer": "A+TEST*9"}}), encoding="utf-8")
        client = Vies(self.path, ["ie"])
        self.assertEqual(client.aliases("ie"), ["test-valid", "test-invalid", "buyer"])
        root, _ = reply("IE", "A+TEST*9")
        with patch("adapters.eu_vies._request", return_value=(200, ET.tostring(root))) as remote:
            status = client.check("ie", "buyer")
            remote.assert_called_once_with("prod", "IE", "A+TEST*9")
        self.assertEqual(status["environment"], "prod")
        for sensitive in ("A+TEST*9", "Fictional Trader", "Private address"):
            self.assertNotIn(sensitive, json.dumps(status))

    def test_mismatch_and_unavailable_are_never_returned_as_invalid(self):
        for key, replacement in (("countryCode", "PL"), ("vatNumber", "200"), ("valid", "unknown"),
                                 ("requestDate", "2024-02-31"), ("requestDate", "2024-02-01+24:00")):
            root, response = reply()
            response.find(VIES + key).text = replacement
            with self.subTest(key=key, replacement=replacement), self.assertRaises(ViesUnavailable):
                verification(200, ET.tostring(root), "DE", "100", "test")
        root, response = reply()
        ET.SubElement(response, VIES + "vatNumber").text = "100"
        with self.assertRaises(ViesUnavailable):
            verification(200, ET.tostring(root), "DE", "100", "test")
        root, _ = reply(valid="false")
        with self.assertRaises(ViesUnavailable):
            verification(500, ET.tostring(root), "DE", "100", "test")
        root[0][0].tag = SOAP + "Fault"
        with self.assertRaisesRegex(ViesUnavailable, "service fault"):
            verification(500, ET.tostring(root), "DE", "100", "test")
        with self.assertRaises(ViesUnavailable):
            verification(200, b"<!DOCTYPE x>" + ET.tostring(root), "DE", "100", "test")

    def test_mapping_stays_outside_checkout_and_aliases_do_not_shadow_examples(self):
        for raw in ('{"de":{"test-valid":"ABC123"}}', '{"de":{"buyer":"ABC", "buyer":"ABC"}}',
                    '{"us":{"buyer":"ABC123"}}', '{"de":{"abc123":"ABC123"}}',
                    '{"de":{"buyer":"https://example.invalid"}}'):
            self.path.write_text(raw, encoding="utf-8")
            with self.assertRaises(ValueError):
                Vies(self.path, ["de"])
        with self.assertRaisesRegex(ValueError, "outside"):
            Vies(Path(__file__), ["de"])
