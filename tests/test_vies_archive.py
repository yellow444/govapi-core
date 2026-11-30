import json
from pathlib import Path
import secrets
import tempfile
import unittest
from unittest.mock import patch

from adapters.eu_vies import Vies, ViesUnavailable
from adapters.vies_archive import ViesArchive


class ViesArchiveTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.mapping = self.root / "partners.json"
        self.key = self.root / "key"
        self.key.write_bytes(secrets.token_bytes(32))
        self.mapping.write_text(json.dumps({"de": {"buyer": "EXAMPLE9"}}), encoding="utf-8")
        self.vies = Vies(self.mapping, ["de", "pl"], self.key)
        self.file = self.root / "export.json"

    def feed(self, alias="buyer"):
        prod = alias == "buyer"
        return {"schema": 1, "service": "vies", "country": "de", "organization": "office",
                "environment": "prod" if prod else "test", "case_binding": [alias, self.vies.binding("de", alias)],
                "items": [{"id": "vies:2096-08-03:valid", "subject": "VAT registration valid",
                           "received_at": "2096-08-03T08:30:10+00:00"}]}

    def write(self, data):
        self.file.write_text(json.dumps(data), encoding="utf-8")

    def test_counterparty_binding_changes_with_key_alias_and_vat(self):
        token = self.vies.binding("de", "buyer")
        self.key.write_bytes(secrets.token_bytes(32))
        self.assertNotEqual(token, Vies(self.mapping, ["de"], self.key).binding("de", "buyer"))
        self.vies.production["de"]["alternate"] = self.vies.production["de"]["buyer"]
        self.assertNotEqual(token, self.vies.binding("de", "alternate"))
        self.vies.production["de"]["buyer"] = "ALTERED8"
        self.assertNotEqual(token, self.vies.binding("de", "buyer"))
        test = Vies(self.mapping, ["de", "pl"])
        self.assertEqual(self.vies.binding("de", "test-valid"), test.binding("de", "test-valid"))
        self.assertNotEqual(test.binding("de", "test-valid"), test.binding("pl", "test-valid"))
        self.assertNotEqual(test.binding("de", "test-valid"), test.binding("de", "test-invalid"))
        with patch("adapters.eu_vies._request") as remote, self.assertRaises(ViesUnavailable):
            test.check("de", "buyer", watch=True)
        remote.assert_not_called()

    def test_reads_offline_with_scope_and_reads_updates_without_exposing_binding(self):
        feed = self.feed()
        self.write(feed)
        with patch("adapters.eu_vies._request", side_effect=AssertionError):
            archive = ViesArchive(self.file, self.vies)
            first = archive.read(1)
            self.assertEqual(first["notifications"], [{"alias": "buyer", "valid": True, "checked_on": "2096-08-03",
                                                      "observed_at": "2096-08-03T08:30:10+00:00"}])
            self.assertNotIn("EXAMPLE9", json.dumps(first))
            self.assertNotIn(feed["case_binding"][1], json.dumps(first))
            self.assertNotIn("office", json.dumps(first))
            self.write({**feed, "organization": "different"})
            with self.assertRaises(ValueError):
                archive.read(1)
            self.write(feed)
            self.vies.production["de"]["buyer"] = "CHANGED9"
            with self.assertRaises(ValueError):
                archive.read(1)

    def test_refuses_foreign_feed_fields_duplicates_and_wrong_test_example(self):
        feed = self.feed("test-valid")
        item, = feed["items"]
        for change in ({"service": "native"}, {"organization": "spaces excluded"}, {"country": "pl"},
                       {"environment": "prod"}, {"items": [item, item]}, {"items": []},
                       {"items": [{**item, "date": "extra"}]}, {"items": [{**item, "received_at": "2096-08-03"}]},
                       {"items": [{**item, "id": "vies:2096-08-03:invalid", "subject": "VAT registration invalid"}]},
                       {"case_binding": ["test-valid", "b" * 64]}):
            self.write({**feed, **change})
            with self.subTest(fields=tuple(change)), self.assertRaises(ValueError):
                ViesArchive(self.file, self.vies)
