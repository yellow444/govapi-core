import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adapters.lao_laoreg import KEYS, DAYS, read_card, registration_binding, selector
from adapters.submission_status import SubmissionStatusError
from public_case_watch import LAOREG_LISTED
from serve import BellExport


EXAMPLE = ("01-IM-00000-00", "SYNTHETIC PRODUCT", "EXAMPLE LICENCE HOLDER")


def synthetic(fields):
    rows = [f'<tr><td class="form_standar_cap">{k}</td><td><input value="{v}"></td></tr>' for k,v in fields]
    return '<title>LAOREG APPLICANTS</title><form id="form_standar"><table><tr><td class="form_standar_cap2">PRODUCT INFORMATION</td></tr>' + ''.join(rows) + '</table></form>'


class LaoRegistrationTests(unittest.TestCase):
    def setUp(self):
        self.fields = list(zip(KEYS, EXAMPLE)) + list(zip(DAYS, ("2099-01-01", "2099-12-31")))

    def test_public_card_and_local_alias(self):
        result = read_card(synthetic(self.fields), EXAMPLE)
        self.assertEqual(result["authorization_date"], "2099-01-01")
        self.assertEqual(result["expiry_date"], "2099-12-31")
        self.assertEqual(result["events"], [])
        self.assertTrue(all(value not in repr(result) for value in EXAMPLE))
        reference = "|".join(EXAMPLE)
        self.assertEqual(selector(reference), list(EXAMPLE))
        self.assertNotEqual(registration_binding(reference), registration_binding(reference.lower().replace("-im-", "-IM-")))

    def test_missing_foreign_ambiguous_or_inverted_record_fails(self):
        for fields in (self.fields[:-1], self.fields + [self.fields[0]], self.fields + [self.fields[-1]],
                       [(k, "OTHER" if k == "Owner name" else v) for k,v in self.fields],
                       [(k, "1999-02-28" if k == "Expiry date" else v) for k,v in self.fields],
                       [(k, "2099-02-30" if k == "Expiry date" else v) for k,v in self.fields]):
            with self.subTest(), self.assertRaises(SubmissionStatusError):
                read_card(synthetic(fields), EXAMPLE)
        for index in range(3):
            other=list(EXAMPLE);other[index] += "X"
            with self.subTest(field=index), self.assertRaises(SubmissionStatusError):
                read_card(synthetic(self.fields), other)

    def test_archive_accepts_two_observed_date_pairs_only_for_the_same_registration(self):
        ref = "|".join(EXAMPLE)
        local = (None, None, None, {"my-product": ref})
        with TemporaryDirectory() as directory:
            file = Path(directory) / "feed.json"
            entries = [{"id": f"laoreg:my-product:2099-01-01.{day}", "subject": f"my-product · {LAOREG_LISTED}",
                        "received_at":"2099-07-01T01:00:00+00:00"} for day in ("2099-12-31", "2101-12-31")]
            feed = {"schema":1, "country":"la", "organization":"office", "environment":"prod",
                    "case_binding":["my-product", registration_binding(ref)], "items":entries}
            file.write_text(json.dumps(feed), encoding="utf-8")
            self.assertEqual(len(BellExport(file, la_provider=local).read()["items"]), 2)
            with self.assertRaises(ValueError):
                BellExport(file, la_provider=(None, None, None, {"my-product": ref + " OTHER"}))
            entries[1]["id"] = entries[0]["id"]
            file.write_text(json.dumps(feed), encoding="utf-8")
            with self.assertRaises(ValueError):
                BellExport(file, la_provider=local)
