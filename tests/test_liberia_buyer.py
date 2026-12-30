import gzip
import json
import unittest

from adapters.liberia_award import read_buyer, read_buyer_awards


def release(number, deadline, buyer="1005"):
    return {"ocid": "ocds-dwjm7l-" + number, "tag": ["compiled"], "initiationType": "tender",
            "buyer": {"id": buyer, "name": "Liberia Revenue Authority"},
            "tender": {"id": number, "title": "Supplies", "mainProcurementCategory": "goods",
                       "status": "active", "tenderPeriod": {"endDate": deadline} if deadline else None}}


class BuyerSearchTests(unittest.TestCase):
    def test_buyer_awards(self):
        rows = [release("1", None), release("2", None), release("3", None, "1006")]
        award = {"id": "7", "status": "active", "date": "2026-01-01T00:00:00Z",
                 "value": {"amount": 10, "currency": "USD"}, "suppliers": [{"id": "5", "name": "Supplier"}]}
        rows[0]["awards"] = [dict(award, id="8"), award]
        rows[2]["awards"] = [dict(award, id="9")]

        def search(buyer):
            raw = gzip.compress("\n".join(map(json.dumps, rows)).encode())
            return read_buyer_awards(raw, buyer)["buyer_awards"]["awards"]

        self.assertEqual([(a["tender_id"], a["id"]) for a in search("1005")], [("1", "7"), ("1", "8")])
        self.assertEqual(search("100"), [])
        rows[1]["awards"] = [award]
        with self.assertRaises(ValueError):
            search("1005")
        with self.assertRaises(ValueError):
            read_buyer_awards(gzip.compress(b""), "1005")

    def test_filters(self):
        day = "2026-12-02"
        rows = [release("1", day + "T23:59:59Z"), release("2", None),
                release("3", day + "T12:00:00Z", "1006"), release("4", "2026-12-03T00:00:00Z")]
        rows[1]["tender"]["tenderPeriod"] = {"startDate": "2026-12-01T12:00:00Z"}
        raw = gzip.compress("\n".join(map(json.dumps, rows)).encode())

        def ids(query):
            return [row["tender_id"] for row in read_buyer(raw, query)["buyer_search"]["tenders"]]

        self.assertEqual(ids("buyer:1005"), ["1", "2", "4"])
        self.assertEqual(ids(f"buyer:1005?status=active&category=goods&from={day}&to={day}"), ["1"])
        self.assertEqual(ids("buyer:1005?status=complete"), [])
        self.assertEqual(ids("buyer:1005?category=works"), [])
        for invalid in ("from=2026-02-30", "from=2026-12-03&to=2026-12-02", "status=active&status=complete"):
            with self.assertRaises(ValueError):
                ids("buyer:1005?" + invalid)

    def test_duplicate_tender(self):
        line = json.dumps(release("1", None))
        with self.assertRaises(ValueError):
            read_buyer(gzip.compress((line + "\n" + line).encode()), "buyer:1005")
