import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from adapters.ethiopia_receipt_order import LIMIT, binding, order_state, selector
from adapters.submission_status import SubmissionStatusError
from public_case_watch import ET_SOURCE, ET_STATES, ET_URL, status_code
from serve import BellExport


NAME = "Example Manufacturing PLC"
REF = "9999999999|" + NAME + "|42|0001-0099"
ROW = {"ORDER_NUMBER": 42, "FROM_TO": "0001-0099", "STATUS": "Printed"}


def payload(rows, name=NAME):
    return json.dumps({"taxpayer": {"name": name}, "orders": rows}).encode()


class MinistryReceiptOrders(TestCase):
    def test_selects_exact_line_and_explicit_provider_status(self):
        tin, name, number, serials = selector(REF)
        self.assertEqual(tin, "9" * 10)
        for state, label in ET_STATES.items():
            unrelated = {**ROW, "FROM_TO": "0100-0199", "STATUS": "Other"}
            self.assertEqual(order_state(payload([unrelated, {**ROW, "STATUS": state}]), name, number, serials), label)

    def test_rejects_mismatch_and_absent_or_ambiguous_evidence(self):
        for raw in (payload([ROW], NAME.lower()), payload([{**ROW, "FROM_TO": "1-99"}]),
                    payload([{**ROW, "ORDER_NUMBER": "42"}]), payload([ROW, ROW]), payload([]),
                    payload([{**ROW, "STATUS": None}]), payload([{**ROW, "STATUS": "Pending"}]),
                    payload([{k: v for k, v in ROW.items() if k != "STATUS"}]),
                    payload([ROW]).replace(b'"STATUS":', b'"STATUS":"Not Printed","STATUS":'),
                    b"<html>sign in</html>", b" " * (LIMIT + 1)):
            with self.assertRaises(SubmissionStatusError):
                order_state(raw, NAME, 42, "0001-0099")
        for invalid in (REF.replace("9999999999", "../example"), REF.replace("42", "042"),
                        REF.replace("0001-0099", "0999-0010"), REF + "|extra"):
            with self.assertRaises(ValueError):
                selector(invalid)

    def test_archive_reopens_offline_with_the_same_source_and_binding(self):
        alias = "my-order"
        def item(status):
            label = ET_STATES[status]
            return {"id": f"watch:{alias}:{status_code(label)}", "subject": f"{alias} · {label}",
                    "received_at": "2096-07-07T10:01:00+00:00"}
        items = [item("Printed"), item("Not Printed")]
        feed = {"schema": 1, "country": "et", "environment": "prod", "organization": "office",
                "source": ET_SOURCE, "source_url": ET_URL, "case_binding": [alias, binding(REF)], "items": items}
        with TemporaryDirectory() as private:
            path = Path(private) / "feed.json"
            provider = (None, None, None, {alias: REF})
            path.write_text(json.dumps(feed))
            self.assertEqual(BellExport(path, et_provider=provider).read()["items"], items)
            for change in ({"environment": "test"}, {"items": [items[0], items[0]]},
                           {"items": [{**items[0], "subject": items[1]["subject"]}]},
                           {"source_url": "https://example.invalid/"}, {"case_binding": [alias, "a"*64]}):
                path.write_text(json.dumps({**feed, **change}))
                with self.assertRaises(ValueError):
                    BellExport(path, et_provider=provider)
