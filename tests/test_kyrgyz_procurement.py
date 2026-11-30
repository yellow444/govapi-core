from copy import deepcopy
import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adapters.kyrgyz_procurement import KyrgyzAward, binding, read_release, selector
from public_case_watch import KG_AWARD, kg_award_dates
from serve import BellExport
from adapters.submission_status import SubmissionStatusError


TENDER = 1
PARTY = "KG-INN-" + "0" * 14
NAME = "Synthetic bidder"
OCID = f"ocds-h7i0z4-{TENDER}"
FIELDS = ["0" * 64, OCID, "1", "2", "3", PARTY, NAME]
RELEASE = {"ocid": OCID, "tag": ["compiled"], "initiationType": "tender", "date": "2022-05-21T10:30:00+06:00",
           "tender": {"id": TENDER}, "awards": [{"id": 2, "status": "active", "date": "2018-01-03T10:00:00+06:00",
                                                "relatedBid": "3"}],
           "bids": {"details": [{"id": "3", "status": "valid", "tenderers": [{"id": PARTY}]}]},
           "parties": [{"id": PARTY, "roles": ["supplier", "tenderer"],
                        "identifier": {"id": "0" * 14, "scheme": "KG-INN", "legalName": NAME}}]}


class KyrgyzAwardTests(unittest.TestCase):
    def test_date_line_can_put_the_earlier_instant_two_calendar_dates_ahead(self):
        release = deepcopy(RELEASE)
        release["awards"][0]["date"] = "2022-06-03T00:01:00+14:00"
        release["date"] = "2022-06-01T23:00:00-12:00"
        result = read_release(release, FIELDS)
        expected = kg_award_dates("2022-06-03.2022-06-01")
        self.assertEqual({field: result[field] for field in expected}, expected)

    def test_different_award_and_release_dates(self):
        out = read_release(RELEASE, selector("|".join(FIELDS)))
        self.assertEqual((out["award_date"], out["compiled_release_date"]), ("2018-01-03", "2022-05-21"))
        self.assertEqual(out["retrieval"], "operator-saved")
        for private in (PARTY, NAME, OCID):
            self.assertNotIn(private, repr(out))

    def test_reject_ambiguous_or_uncorrelated_records(self):
        changes = [
            (["tender", "id"], True), (["awards", 0, "status"], "pending"), (["awards", 0, "relatedBid"], "4"),
            (["awards", 0, "date"], "2023-01-01T00:00:00Z"), (["date"], "2022-10-01T00:00:00Z"),
            (["awards", 0, "date"], "2018-01-03T10:00:00+03:75"), (["date"], "2022-05-21T10:30:00-00:60"),
            (["date"], "2022-05-21T10:30:00+24:00"), (["awards", 0, "date"], "2022-05-21T09:00:00Z"),
            (["bids", "details", 0, "status"], "invalid"), (["bids", "details", 0, "id"], 3),
            (["bids", "details", 0, "tenderers"], [{"id": PARTY}, {"id": "other"}]),
            (["parties", 0, "roles"], ["tenderer"]), (["parties", 0, "identifier", "scheme"], "unknown"),
            (["parties", 0, "identifier", "id"], "1" * 14), (["parties", 0, "identifier", "legalName"], "Other"),
            (["awards"], RELEASE["awards"] * 2), (["parties"], RELEASE["parties"] * 2),
            (["bids", "details"], RELEASE["bids"]["details"] * 2),
        ]
        for keys, replacement in changes:
            release = deepcopy(RELEASE)
            parent = release
            for key in keys[:-1]:
                parent = parent[key]
            parent[keys[-1]] = replacement
            with self.subTest(path=keys), self.assertRaises(SubmissionStatusError):
                read_release(release, FIELDS)

    def test_archive_dates_must_agree_with_the_original(self):
        with TemporaryDirectory() as directory:
            release = deepcopy(RELEASE)
            release["awards"][0]["date"] = "2022-06-02T00:10:00+06:00"
            release["date"] = "2022-06-01T19:00:00Z"
            raw = json.dumps(release).encode()
            digest = sha256(raw).hexdigest()
            (Path(directory) / f"{digest}.json").write_bytes(raw)
            ref = "|".join([digest, *FIELDS[1:]])
            local = (KyrgyzAward(directory), None, None, {"my-bid": ref})
            entry = {"id": "kg-award:my-bid:2022-06-02.2022-06-01", "subject": f"my-bid · {KG_AWARD}",
                     "received_at": "2026-01-01T08:00:00+00:00"}
            feed = {"schema": 1, "country": "kg", "organization": "my-office", "environment": "prod",
                    "case_binding": ["my-bid", binding(ref)], "items": [entry]}
            file = Path(directory) / "feed.json"
            file.write_text(json.dumps(feed), encoding="utf-8")
            self.assertEqual(len(BellExport(file, kg_provider=local).read()["items"]), 1)
            entry["id"] = "kg-award:my-bid:2022-06-01.2022-06-01"
            file.write_text(json.dumps(feed), encoding="utf-8")
            with self.assertRaises(ValueError):
                BellExport(file, kg_provider=local)

    def test_verify_original_digest_and_duplicate_json_fields(self):
        with TemporaryDirectory() as directory:
            raw = json.dumps(RELEASE).encode()
            for data in [raw, raw.replace(b'"ocid":', b'"ocid":"duplicated", "ocid":')]:
                digest = sha256(data).hexdigest()
                path = Path(directory) / f"{digest}.json"
                path.write_bytes(data)
                reference = "|".join([digest, *FIELDS[1:]])
                client = KyrgyzAward(directory)
                if data == raw:
                    self.assertEqual(client.status(reference)["award_date"], "2018-01-03")
                else:
                    with self.assertRaises(SubmissionStatusError):
                        client.status(reference)
                path.write_bytes(data + b" ")
                with self.assertRaises(SubmissionStatusError):
                    client.status(reference)
