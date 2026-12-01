import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from adapters.sierra_leone_contracts import NppaContract, binding, read_contract, selector
from adapters.submission_status import SubmissionStatusError
from public_case_watch import SL_SIGNED, SL_SOURCE, SL_URL
from serve import BellExport


REF = "2021|EXAMPLE-001|Example Agency|Example Supplier"
HEADER = "<tr><th>ENTITY</th><th>PROCUREMENT NUMBER</th><th>WINNER</th><th>CONTRACT SIGNED DATE</th></tr>"
ROW = "<tr><td>Example Agency</td><td>EXAMPLE-001</td><td>Example Supplier</td><td>12 May 2021</td></tr>"


def register(rows, title="SIGNED CONTRACTS  2021"):
    return f"<h3>{title}</h3><table>{HEADER}{rows}</table>".encode()


class PublishedContracts(TestCase):
    def test_one_register_read_is_shared_then_expires(self):
        client = NppaContract()
        with patch.object(client, "_fetch", side_effect=[register(ROW), SubmissionStatusError("unavailable")]) as fetch:
            with patch("adapters.sierra_leone_contracts.monotonic", return_value=100):
                self.assertEqual(client.status(REF)["contract_signed_on"], "2021-05-12")
                with self.assertRaises(SubmissionStatusError):
                    client.status(REF.replace("Example Supplier", "Another supplier"))
            fetch.assert_called_once()
            with patch("adapters.sierra_leone_contracts.monotonic", return_value=161):
                with self.assertRaises(SubmissionStatusError):
                    client.status(REF)
            self.assertEqual(fetch.call_count, 2)

    def test_archive_reopens_and_an_edited_date_breaks_the_binding(self):
        source = (None, None, None, {"my-award": REF})
        item = {"id":"nppa-contract:my-award:2021-05-12","subject":f"my-award · {SL_SIGNED}",
                "received_at":"2021-05-15T12:05:00+00:00"}
        feed = {"country":"sl","organization":"my-office","schema":1,"environment":"prod",
                "case_binding":["my-award",binding(REF, "2021-05-12")],
                "source":SL_SOURCE,"source_url":SL_URL,"items":[item]}
        with TemporaryDirectory() as work:
            path = Path(work)/"award.json"
            path.write_text(json.dumps(feed))
            self.assertEqual(BellExport(path, sl_provider=source).read()["items"], [item])
            item["id"] = "nppa-contract:my-award:2021-05-13"
            path.write_text(json.dumps(feed))
            with self.assertRaises(ValueError):
                BellExport(path, sl_provider=source)

    def test_exact_row_and_signature_date(self):
        self.assertEqual(read_contract(register(ROW), REF), "2021-05-12")
        for rows in (ROW + ROW, ROW.replace("2021", "1970"), ROW.replace("May", "XYZ"),
                     ROW.replace("12 May", "31 February"), ROW.replace("Example Supplier", "Another supplier")):
            with self.assertRaises(SubmissionStatusError):
                read_contract(register(rows), REF)
        with self.assertRaises(SubmissionStatusError):
            read_contract(register(ROW, "Bid opportunities"), REF)
        with self.assertRaises(ValueError):
            selector(REF.replace("2021|", "future|"))
        with self.assertRaises(ValueError):
            binding(REF, "1970-01-01")
        self.assertNotEqual(binding(REF, "2021-05-12"), binding(REF, "2021-05-13"))

    def test_quarter_is_enforced_for_the_named_edition(self):
        qtr = "SIGNED CONTRACTS DATABASE 2022 1st QUARTER"
        ref = REF.replace("2021|", "2022-q1|")
        self.assertEqual(read_contract(register(ROW.replace("May 2021", "March 2022"), qtr), ref), "2022-03-12")
        with self.assertRaises(SubmissionStatusError):
            read_contract(register(ROW.replace("May 2021", "May 2022"), qtr), ref)
