import json
from pathlib import Path
import unittest

from adapters.malawi_eis import normalize_lookup_response
from adapters.submission_status import SubmissionStatusError


class MalawiInvoiceLookupTests(unittest.TestCase):
    def setUp(self):
        fixture_path = Path(__file__).resolve().parents[1] / "docs/countries/mw/fixtures/lookup-found.json"
        self.payload = json.loads(fixture_path.read_text(encoding="utf-8"))

    def test_synthetic_saved_lookup_matches_expected_invoice(self):
        self.assertEqual(normalize_lookup_response(self.payload, "SYNTHETIC-MW-0001"),
                         {"state": "Invoice record present", "events": []})

    def test_unsuccessful_or_mismatched_response_is_not_a_status_match(self):
        with self.assertRaises(SubmissionStatusError):
            normalize_lookup_response(self.payload, "a-different-invoice")
        failed = {**self.payload, "statusCode": 500}
        with self.assertRaises(SubmissionStatusError):
            normalize_lookup_response(failed, "SYNTHETIC-MW-0001")


if __name__ == "__main__":
    unittest.main()
