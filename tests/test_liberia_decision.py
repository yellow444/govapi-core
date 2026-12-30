import gzip
import json
import unittest

from adapters.liberia_award import read_decision


def release(tender, award):
    return {"ocid": "ocds-dwjm7l-" + tender, "tag": ["compiled"], "initiationType": "tender",
            "tender": {"id": tender}, "awards": [{"id": award, "status": "active",
                "date": "2026-08-25T15:12:59Z", "suppliers": [{"id": "1195", "name": "PETRO TRADE INC"}],
                "value": {"amount": 299999.72, "currency": "USD"}}]}


class DecisionTests(unittest.TestCase):
    def test_exact_id_and_missing_description(self):
        rows = [release("49327", "1670"), release("123", "167")]
        raw = gzip.compress("\n".join(map(json.dumps, rows)).encode())
        decision = read_decision(raw, "1670")["decision"]
        self.assertEqual(decision["tender_id"], "49327")
        self.assertIsNone(decision["description"])
        with self.assertRaises(ValueError):
            read_decision(raw, "16")

    def test_ambiguous_award(self):
        rows = [release("49327", "1670"), release("123", "1670")]
        with self.assertRaises(ValueError):
            read_decision(gzip.compress("\n".join(map(json.dumps, rows)).encode()), "1670")
