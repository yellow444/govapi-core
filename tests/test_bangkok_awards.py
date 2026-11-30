import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from adapters.bangkok_awards import BangkokAward
from adapters.submission_status import SubmissionStatusError


class BangkokAwardTests(TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "test.jsonl.gz"
        self.ocid = "ocds-bq4ldt-example"
        self.award = {"id": "a1", "date": "2024-01-01T18:00:00Z"}

    def write(self, records):
        with gzip.open(self.path, "wt", encoding="utf-8") as stream:
            for record in records:
                stream.write(json.dumps(record) + "\n")
        return BangkokAward(self.path)

    def test_converts_to_bangkok_date_without_inferring_status(self):
        source = self.write([{"ocid": self.ocid, "awards": [self.award]}])
        result = source.status(self.ocid + "|a1")
        self.assertEqual((result["state"], result["award_date"]), ("Dated award entry published", "2024-01-02"))
        self.assertIn("CC BY 4.0", result["source"])
        self.assertEqual(result["events"], [])

    def test_rejects_missing_duplicate_and_undated_entries(self):
        row = {"ocid": self.ocid, "awards": [self.award]}
        for rows in ([], [dict(row, ocid="ocds-bq4ldt-other")], [row, row],
                     [dict(row, awards=[self.award, self.award])], [dict(row, awards=[{"id": "a2"}])],
                     [dict(row, awards=[{"id": "a1"}])], [dict(row, awards=[dict(self.award, date="2024-01-01")])]):
            with self.subTest(rows=rows), self.assertRaises(SubmissionStatusError):
                self.write(rows).status(self.ocid + "|a1")
