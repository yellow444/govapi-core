import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from adapters.madrid_designations import MadridDesignations
from adapters.provider_status import ProviderStatuses
from adapters.submission_status import SubmissionStatusError


REG = "9900001A"
OTHER = "9900002"


def action(tag="GP18N", office="OM", document="9990001", pub="20260515", extra=""):
    return f'<{tag} INTOFF="{office}" DOCID="{document}" REGRDAT="20260510" PUBDATE="{pub}" {extra}/>'


def mark(office_actions, registration=REG):
    return f'<MARKGR INTREGN="{registration}"><CURRENT/>{office_actions}</MARKGR>'


class MadridRecords(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)

    def load(self, marks, *, zipped=False, wrong_hash=False, extra_xml=False):
        doc = ('<?xml version="1.0"?><!DOCTYPE ROMARIN SYSTEM "romarin.dtd">'
               '<ROMARIN EXTRDATE="20260518">' + marks + '</ROMARIN>').encode()
        path = self.base / ("file.zip" if zipped else "file.xml")
        if zipped:
            with ZipFile(path, "w") as archive:
                archive.writestr("official.xml", doc)
                archive.writestr("image.jpg", b"sample")
                if extra_xml:
                    archive.writestr("other.xml", doc)
        else:
            path.write_bytes(doc)
        config = {"exports": {"daily": {"file": path.name, "sha256": "a"*64 if wrong_hash else hashlib.sha256(path.read_bytes()).hexdigest()}},
                  "cases": {"om": {"my-mark": {"export": "daily", "registration": REG}},
                            "cu": {"my-mark": {"export": "daily", "registration": REG}}}}
        settings = self.base / "madrid.json"
        settings.write_text(json.dumps(config), encoding="utf-8")
        return MadridDesignations(settings, {"om", "cu"})

    def test_cutoff_office_registration_and_private_identity(self):
        one = action(extra='NOTDATE="20260513"')
        future = action("R18NT", pub="20260701", document="9990002")
        other = action("RFNT", office="CU")
        reader = self.load(mark(one + other + future + one) + mark(action("RFNP"), OTHER), zipped=True)
        value = reader.status("om", "my-mark")
        self.assertEqual(value["actions"], [{"status": "Statement of grant of protection", "published_on": "2026-05-15",
                                             "recorded_on": "2026-05-10", "notified_on": "2026-05-13"}])
        self.assertEqual(reader.status("cu", "my-mark")["actions"][0]["status"], "Total refusal of protection")
        for secret in (REG, OTHER, "9990001", "binding", '"key"'):
            self.assertNotIn(secret, json.dumps(value))
        watch = reader.status("om", "my-mark", watch=True)
        self.assertEqual(watch["binding"], reader.archive_binding("om", "my-mark"))
        self.assertNotEqual(watch["binding"], reader.archive_binding("cu", "my-mark"))
        self.assertEqual(len(watch["events"][0]["key"]), 64)

    def test_rejects_ambiguous_evidence_or_digest_for_selected_case(self):
        for body in (mark(action() + action("RFNT")), mark(action()) + mark(action()), mark(action("UNKNOWN")),
                     mark('<CURRENT>' + action() + '</CURRENT>'), mark(action(pub="20260230")), mark(action(), OTHER)):
            with self.subTest():
                with self.assertRaises(SubmissionStatusError):
                    self.load(body).status("om", "my-mark")
        with self.assertRaises(ValueError):
            self.load(mark(action()), wrong_hash=True)
        with self.assertRaises(ValueError):
            self.load(mark(action()), zipped=True, extra_xml=True)

    def test_existing_national_provider_and_madrid_aliases_share_country(self):
        providers = ProviderStatuses(None, {})
        providers.madrid = self.load(mark(action()))
        providers.providers["om"] = (None, None, "National service", {"local-case": "private-selector"})
        self.assertEqual(providers.list("om"), {"kind": "Configured records", "references": ["local-case", "my-mark"]})
        self.assertEqual(providers.status("om", "my-mark")["kind"], "WIPO Madrid designation")
        with self.assertRaises(KeyError):
            providers.list("zz")
