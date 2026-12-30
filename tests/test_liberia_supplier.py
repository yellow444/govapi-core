import gzip
import json

from adapters.liberia_award import read_supplier
import unittest

from public_case_watch import liberia_supplier_key


def award():
    return {"id": "7", "status": "active", "date": "2026-01-01T00:00:00Z",
            "value": {"amount": 10, "currency": "USD"},
            "suppliers": [{"id": "1195", "name": "PETRO TRADE INC"}]}


class SupplierHistoryTest(unittest.TestCase):
    def test_duplicate_award(self):
        row = dict(award(), tender_id="11")
        with self.assertRaises(ValueError):
            liberia_supplier_key({"supplier_id": "1195", "awards": [row, row]})

    def test_supplier_across_tenders(self):
        releases = [{"ocid": "ocds-dwjm7l-" + number, "tag": ["compiled"],
                     "initiationType": "tender", "tender": {"id": number},
                     "awards": [award()]} for number in ("12", "11")]
        raw = gzip.compress("\n".join(map(json.dumps, releases)).encode())
        rows = read_supplier(raw, "1195")["supplier_history"]["awards"]
        self.assertEqual([row["tender_id"] for row in rows], ["11", "12"])
        self.assertEqual(read_supplier(raw, "119")["supplier_history"]["awards"], [])
