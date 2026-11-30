import hashlib
import json
import os
from pathlib import Path
import secrets
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from adapters.iran_invoice_lifecycle import read_result
from adapters.iran_invoice_live import TaxpayerInvoices, invoice_binding
from adapters.submission_status import SubmissionStatusError
from public_case_watch import IR_LIFECYCLE


class IranLifecycleTests(unittest.TestCase):
    def setUp(self):
        private = TemporaryDirectory()
        self.addCleanup(private.cleanup)
        self.root = Path(private.name)
        self.tax = secrets.token_hex(11).upper()
        self.other = secrets.token_hex(11).upper()
        self.env = patch.dict(os.environ, {"GOVAPI_IR_INQUIRY_DIR": str(self.root)})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.row = {"taxId": self.tax, "invoiceStatus": "APPROVED", "article6Status": "NOT_EXCEEDED", "error": None}

    def saved(self, rows, requested=None, env="specimen"):
        capture = {"method": "GET", "operation": "inquiry-invoice-status",
                   "taxIds": [self.tax] if requested is None else requested, "response": rows}
        raw = json.dumps(capture).encode()
        (self.root / "example.json").write_bytes(raw)
        return f"{env}|lifecycle|example|{self.tax}|{hashlib.sha256(raw).hexdigest()}"

    def test_match_request_and_response_and_reopen_earlier_observations(self):
        ref = self.saved([{**self.row, "taxId": " " + self.tax}, {**self.row, "taxId": self.other}], [self.other, self.tax])
        first = TaxpayerInvoices({"invoice": ref}, self.root)
        status = first.status(ref)
        self.assertEqual((status["invoice_status"], status["article6_status"]), ("APPROVED", "NOT_EXCEEDED"))
        self.assertNotIn(self.tax, json.dumps(status))
        self.assertFalse(first.confirms_archive(ref, status["state"]))
        first.observe(ref, status["state"])
        ref2 = self.saved([{**self.row, "invoiceStatus": "CANCELED", "article6Status": "EXCEEDED"}])
        reopened = TaxpayerInvoices({"invoice": ref2}, self.root)
        self.assertEqual(invoice_binding(ref), invoice_binding(ref2))
        self.assertTrue(reopened.confirms_archive(ref2, status["state"]))
        self.assertFalse(reopened.confirms_archive(ref2, IR_LIFECYCLE["CANCELED"]))
        self.assertEqual(reopened.status(ref2)["article6_status"], "EXCEEDED")
        for requested, rows in (([self.other], [self.row]), ([self.tax], [{**self.row, "taxId": self.other}]),
                                ([self.tax, self.tax], [self.row]), ([self.tax], [self.row, self.row])):
            ref = self.saved(rows, requested)
            with self.assertRaises(SubmissionStatusError):
                first.status(ref)

    def test_all_documented_states_and_non_evidence(self):
        for key, label in IR_LIFECYCLE.items():
            self.assertEqual(read_result([{**self.row, "invoiceStatus": key}], self.tax, "test")["state"], label)
        for extra in ({"error": "ACCESS_DENIED"}, {"error": "NOT_FOUND"}, {"invoiceStatus": "OTHER"},
                      {"article6Status": None}, {"taxId": " " + self.tax}):
            ref = self.saved([{**self.row, **extra}], env="prod")
            with self.assertRaises(SubmissionStatusError):
                TaxpayerInvoices({"invoice": ref}, self.root).status(ref)

    def test_authenticated_query_sends_only_one_tax_id_and_checks_response_scope(self):
        caller = secrets.token_hex(3).upper()
        ref = f"live|prod|lifecycle|{caller}|{self.tax}"
        client = TaxpayerInvoices({"single": ref}, self.root)
        with patch("adapters.iran_invoice_live.issuer_credentials", return_value=(object(), object())), \
                patch("adapters.iran_invoice_live.request_token", return_value="ephemeral") as sign, \
                patch("adapters.iran_invoice_live.get_json", side_effect=[{"nonce": "challenge"}, [self.row]]) as fetch:
            result = client.status(ref)
        self.assertEqual(sign.call_args.args[:2], ("challenge", caller))
        self.assertEqual([c.args for c in fetch.call_args_list],
                         [("nonce?timeToLive=20",), ("inquiry-invoice-status?taxIds=" + self.tax, "ephemeral")])
        self.assertEqual((result["environment_source"], result["invoice_status"]), ("provider-endpoint", "APPROVED"))
        self.assertNotEqual(invoice_binding(ref), invoice_binding(self.saved([self.row], env="prod")))
        for rows in ([self.row, {**self.row, "taxId": self.other}], [self.row, self.row], []):
            with self.assertRaises(ValueError):
                read_result(rows, self.tax, "prod", live=True)
