from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import gzip
import json
import unittest

from adapters.kosovo_procurement import KosovoAward, binding
from adapters.submission_status import SubmissionStatusError
from public_case_watch import KOSOVO_AWARD
from serve import BellExport


OCID = "ocds-uhzcmx-synthetic"
TENDER = "TEST-EXAMPLE"
AWARD = "00000000-0000-4000-8000-000000000001"
SUPPLIER = "00000000-0000-4000-8000-000000000002"
COMPANY = "EXAMPLE COMPANY"
PARTY = {"party": {"uID": SUPPLIER, "name": COMPANY, "identity": {"orgSchema": "XK", "legalName": COMPANY}}}
ITEM = {"uID": AWARD, "tenderNumber": TENDER, "awardStatus": {}, "date": "2099-02-19T10:15:20.123", "suppliers": [PARTY]}
RELEASE = {"ocid": OCID, "tender": {"id": TENDER}, "award": [ITEM]}


class KosovoAwardTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        self.reader = KosovoAward(self.directory)

    def archive(self, *rows, raw=None):
        if raw is None:
            raw = gzip.compress(b"\n".join(json.dumps(row).encode() for row in rows))
        digest = sha256(raw).hexdigest()
        (self.directory / (digest + ".jsonl.gz")).write_bytes(raw)
        return "|".join((digest, OCID, TENDER, AWARD, SUPPLIER, COMPANY))

    def test_match_bound_to_one_award_and_legal_supplier(self):
        ref = self.archive(RELEASE)
        result = self.reader.status(ref)
        self.assertEqual((result["state"], result["award_date"], result["events"]), (KOSOVO_AWARD, "2099-02-19", []))
        self.assertNotIn(COMPANY, str(result))
        for changed in ({**ITEM, "awardStatus": {"active": True}}, {**ITEM, "tenderNumber": "OTHER"},
                        {**ITEM, "suppliers": [PARTY, PARTY]}, {**ITEM, "date": "2099-02-30T10:00:00"},
                        {**ITEM, "suppliers": [{"party": {**PARTY["party"], "identity": {"orgSchema": "XK"}}}]}):
            with self.assertRaises(SubmissionStatusError):
                self.reader.status(self.archive({**RELEASE, "award": [changed]}))
        decoy = deepcopy(RELEASE)
        decoy["award"] = [{**ITEM, "uID": SUPPLIER, "date": "2099-02-15T00:00:00"}]
        self.assertEqual(self.reader.status(self.archive({**RELEASE, "award": [*decoy["award"], ITEM]}))["award_date"], "2099-02-19")
        for rows in ((RELEASE, RELEASE), ({**RELEASE, "award": [ITEM, ITEM]},), (decoy,)):
            with self.assertRaises(SubmissionStatusError):
                self.reader.status(self.archive(*rows))

    def test_gzip_limits_integrity_and_duplicate_fields(self):
        ref = self.archive(RELEASE)
        for bound in ("MAX_COMPRESSED", "MAX_LINE", "MAX_DATA"):
            with patch("adapters.kosovo_procurement." + bound, 10), self.assertRaises(SubmissionStatusError):
                self.reader.status(ref)
        for data in (gzip.compress(b'{"ocid":"a","ocid":"b"}'), gzip.compress(b"wrong"), gzip.compress(b"{}")[:-4]):
            with self.assertRaises(SubmissionStatusError):
                self.reader.status(self.archive(raw=data))
        (self.directory / (ref.split("|")[0] + ".jsonl.gz")).write_bytes(b"changed")
        with self.assertRaises(SubmissionStatusError):
            self.reader.status(ref)

    def test_notification_day_is_checked_against_the_original(self):
        ref = self.archive(RELEASE)
        alias = "my-award"
        item = {"id": "pprc-award:my-award:2099-02-19", "subject": f"{alias} · {KOSOVO_AWARD}",
                "received_at": "2099-02-20T10:00:00+00:00"}
        data = {"schema": 1, "country": "xk", "organization": "office", "environment": "prod",
                "case_binding": [alias, binding(ref)], "items": [item]}
        file = self.directory / "feed.json"
        provider = (self.reader, None, "", {alias: ref})
        file.write_text(json.dumps(data), encoding="utf8")
        self.assertEqual(BellExport(file, xk_provider=provider).read()["items"][0]["id"], item["id"])
        item["id"] = "pprc-award:my-award:2099-02-18"
        file.write_text(json.dumps(data), encoding="utf8")
        with self.assertRaises(ValueError):
            BellExport(file, xk_provider=provider)
