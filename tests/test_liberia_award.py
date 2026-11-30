from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adapters.liberia_award import LiberiaAward, ORIGIN, RESOURCE, read_award, selector
from adapters.submission_status import SubmissionStatusError


OCID = "ocds-dwjm7l-synthetic"
PARTY = {"id": "99", "name": "Example Supplier Ltd"}
FIELDS = ["0" * 64, OCID, "11", "22", PARTY["id"], PARTY["name"]]
AWARD = {"id": "22", "status": "active", "suppliers": [PARTY], "date": "2099-03-01T12:00:00Z"}
RELEASE = {"ocid": OCID, "tag": ["compiled"], "initiationType": "tender", "tender": {"id": "11"},
           "parties": [{**PARTY, "roles": ["tenderer"]}], "awards": [AWARD]}
PACKAGE = {"version": "1.1", "uri": ORIGIN + RESOURCE + OCID + "/COMPILED", "publisher": {"name": "Liberia: PPCC"},
           "publishedDate": "2099-03-03T08:01:02Z", "releases": [RELEASE]}


class LiberiaAwardTests(unittest.TestCase):
    def test_one_compiled_award_preserves_both_source_times(self):
        with TemporaryDirectory() as d:
            raw = json.dumps(PACKAGE).encode()
            digest = sha256(raw).hexdigest()
            path = Path(d) / (digest + ".json")
            path.write_bytes(raw)
            reader = LiberiaAward(d)
            ref = "|".join([digest, *FIELDS[1:]])
            result = reader.status(ref)
            self.assertEqual((result["award_at"], result["package_published_at"]), (AWARD["date"], PACKAGE["publishedDate"]))
            self.assertEqual(result["state"], "PPCC lists an active award for the selected supplier")
            self.assertNotIn(PARTY["name"], str(result))
            path.write_bytes(raw + b" ")
            with self.assertRaises(SubmissionStatusError):
                reader.status(ref)

    def test_wrong_issuer_case_supplier_and_lifecycle_fail(self):
        for path, value in [
                (["publisher", "name"], "Unrelated authority"), (["uri"], ORIGIN + RESOURCE + OCID + "/VERSIONED"),
                (["releases"], [RELEASE, RELEASE]), (["releases", 0, "ocid"], "different"),
                (["releases", 0, "tag"], ["award"]), (["releases", 0, "tender", "id"], "00"),
                (["releases", 0, "awards"], [AWARD, AWARD]), (["releases", 0, "awards", 0, "id"], "00"),
                (["releases", 0, "awards", 0, "status"], "cancelled"),
                (["releases", 0, "awards", 0, "suppliers"], [PARTY, PARTY]),
                (["releases", 0, "awards", 0, "suppliers"], [{"id": "other", "name": PARTY["name"]}]),
                (["releases", 0, "parties"], [PARTY, PARTY]), (["releases", 0, "parties"], [{**PARTY, "name": "Other"}]),
                (["publishedDate"], "2099-02-30T01:00:00Z"), (["releases", 0, "awards", 0, "date"], "2099-03-01")]:
            package = deepcopy(PACKAGE)
            parent = package
            for key in path[:-1]:
                parent = parent[key]
            parent[path[-1]] = value
            with self.subTest(field=path), self.assertRaises(SubmissionStatusError):
                read_award(package, FIELDS)
        with self.assertRaises(ValueError):
            selector("|".join([*FIELDS[:1], "https://example.invalid/", *FIELDS[2:]]))
