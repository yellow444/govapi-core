"""Synthetic NAV v3 item binding and send-once coverage. All transport is local."""

import base64
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import hashlib
from importlib.util import find_spec
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from adapters.hungary_nav import API, BASE, COMMON, DATA, NS, NavInvoiceTest, NavStatusError, invoice_identity
from adapters.hungary_nav_pilot import NavPilot, PILOT


def invoice():
    return (
        f'<InvoiceData xmlns="{DATA}" xmlns:b="{BASE}"><invoiceNumber>GOVAPI-TEST-DEMO</invoiceNumber>'
        "<invoiceIssueDate>2026-01-01</invoiceIssueDate><completenessIndicator>false</completenessIndicator>"
        "<invoiceMain><invoice><invoiceHead><supplierInfo><supplierTaxNumber><b:taxpayerId>11111111</b:taxpayerId>"
        "</supplierTaxNumber></supplierInfo><customerInfo><customerVatStatus>DOMESTIC</customerVatStatus>"
        "<customerVatData><customerTaxNumber><b:taxpayerId>22222222</b:taxpayerId></customerTaxNumber></customerVatData>"
        "</customerInfo><invoiceDetail><invoiceCategory>NORMAL</invoiceCategory></invoiceDetail></invoiceHead>"
        "<invoiceLines><line><lineNumber>1</lineNumber></line></invoiceLines><invoiceSummary/>"
        "</invoice></invoiceMain></InvoiceData>"
    ).encode()


def client():
    return NavInvoiceTest(
        "testuser", "fixture", "11111111", "example signing", "X" * 18, "Example", "owner@example.invalid"
    )


def row(index, state, raw, extra=""):
    return (
        f"<processingResult><index>{index}</index>{extra}<invoiceStatus>{state}</invoiceStatus>"
        "<compressedContentIndicator>false</compressedContentIndicator><originalRequest>"
        + base64.b64encode(raw).decode()
        + "</originalRequest></processingResult>"
    )


def processing(rows):
    return ET.fromstring(
        f'<QueryTransactionStatusResponse xmlns="{API}"><processingResults>{rows}'
        "<originalRequestVersion>3.0</originalRequestVersion></processingResults></QueryTransactionStatusResponse>"
    )


def selected(index=1):
    return "syntheticTransaction|" + str(index) + "|" + hashlib.sha256(invoice()).hexdigest()


class NavItemTests(unittest.TestCase):
    def test_select_original_index_and_preserve_transaction_summary(self):
        nav = client()
        results = processing(row(1, "ABORTED", b"different") + row(2, "DONE", invoice()))
        with patch.object(nav, "exchange", return_value=results) as submit:
            self.assertEqual(nav.status(selected(2))["state"], "DONE")
            self.assertEqual(
                ET.fromstring(submit.call_args.args[1]).findtext("a:returnOriginalRequest", namespaces=NS),
                "true",
            )
            self.assertEqual(nav.status("syntheticTransaction")["state"], "DONE (1), ABORTED (1)")
            self.assertEqual(
                ET.fromstring(submit.call_args.args[1]).findtext("a:returnOriginalRequest", namespaces=NS),
                "false",
            )

    def test_refuse_wrong_raw_missing_duplicate_and_batch(self):
        for rows in (
            row(1, "DONE", b"wrong"),
            row(2, "DONE", invoice()),
            row(1, "DONE", invoice()) * 2,
            row(1, "DONE", invoice(), "<batchIndex>1</batchIndex>"),
            row(1, "UNKNOWN", invoice()),
        ):
            nav = client()
            with (
                patch.object(nav, "exchange", return_value=processing(rows)),
                self.assertRaises(NavStatusError),
            ):
                nav.status(selected())
        with self.assertRaises(NavStatusError):
            invoice_identity(invoice(), "11111111", "33333333")
        with self.assertRaises(NavStatusError):
            invoice_identity(invoice().replace(b"GOVAPI-TEST-DEMO", b"UNMARKED"), "11111111", "22222222")

    def test_signed_status_request(self):
        nav = client()
        now = datetime(2026, 1, 2, 3, 4, 5, tzinfo=timezone.utc)
        root = ET.fromstring(nav.request("syntheticTransaction", "exampleId", now))
        self.assertEqual(
            root.findtext("c:user/c:requestSignature", namespaces=NS),
            hashlib.sha3_512(b"exampleId20260102030405example signing").hexdigest().upper(),
        )


@unittest.skipUnless(find_spec("cryptography"), "Install the optional NAV TEST sender dependency.")
class NavSenderTests(unittest.TestCase):
    def pilot(self, path):
        return NavPilot(client(), path, "22222222", "A" * 16)

    def test_declared_token_and_manage_signature_single_create(self):
        from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
        from cryptography.hazmat.primitives.padding import PKCS7

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / "invoice.xml").write_bytes(invoice())
            pilot = self.pilot(path)
            calls = []

            def serve(operation, body, rid):
                calls.append(operation)
                request = ET.fromstring(body)
                if operation == "tokenExchange":
                    start = datetime.now(timezone.utc) - timedelta(minutes=1)
                    end = start + timedelta(minutes=5)
                    pad = PKCS7(128).padder()
                    enc = Cipher(algorithms.AES(b"A" * 16), modes.ECB()).encryptor()
                    value = base64.b64encode(
                        enc.update(pad.update(b"example-token") + pad.finalize()) + enc.finalize()
                    ).decode()
                    return ET.fromstring(
                        f'<r xmlns="{API}"><encodedExchangeToken>{value}</encodedExchangeToken>'
                        f"<tokenValidityFrom>{start.isoformat().replace('+00:00', 'Z')}</tokenValidityFrom>"
                        f"<tokenValidityTo>{end.isoformat().replace('+00:00', 'Z')}</tokenValidityTo></r>"
                    )
                self.assertEqual(operation, "manageInvoice")
                self.assertEqual(request.findtext("a:exchangeToken", namespaces=NS), "example-token")
                items = request.findall("a:invoiceOperations/a:invoiceOperation", NS)
                self.assertEqual(len(items), 1)
                self.assertEqual(items[0].findtext("a:index", namespaces=NS), "1")
                self.assertEqual(items[0].findtext("a:invoiceOperation", namespaces=NS), "CREATE")
                encoded = items[0].findtext("a:invoiceData", namespaces=NS)
                self.assertEqual(base64.b64decode(encoded), invoice())
                stamp = datetime.fromisoformat(
                    request.findtext("c:header/c:timestamp", namespaces=NS)
                ).strftime("%Y%m%d%H%M%S")
                indexed = hashlib.sha3_512(("CREATE" + encoded).encode()).hexdigest().upper()
                self.assertEqual(
                    request.findtext("c:user/c:requestSignature", namespaces=NS),
                    hashlib.sha3_512((rid + stamp + "example signing" + indexed).encode())
                    .hexdigest()
                    .upper(),
                )
                return ET.fromstring(
                    f'<r xmlns="{API}"><transactionId>syntheticTransaction</transactionId></r>'
                )

            with patch.object(pilot.client, "exchange", side_effect=serve):
                self.assertIn("assigned", pilot.send_one()["state"])
                self.assertIn("recorded", pilot.send_one()["state"])
            self.assertEqual(calls, ["tokenExchange", "manageInvoice"])
            self.assertEqual(
                self.pilot(path).reference_binding(PILOT), client().reference_binding(selected())
            )

    def test_unknown_outcome_cannot_resend_after_restart_or_concurrently(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / "invoice.xml").write_bytes(invoice())
            pilot = self.pilot(path)
            with (
                patch.object(pilot, "token", return_value="fixture-token"),
                patch.object(pilot.client, "exchange", side_effect=NavStatusError("unconfirmed")) as dispatch,
            ):
                with ThreadPoolExecutor(2) as pool:
                    results = list(pool.map(lambda _: pilot.send_one()["state"], range(2)))
            self.assertEqual(dispatch.call_count, 1)
            self.assertTrue(any("unconfirmed" in value for value in results))
            restarted = self.pilot(path)
            self.assertEqual(restarted.status(PILOT)["state"], "Outcome unconfirmed")
            self.assertIn("recorded", restarted.send_one()["state"])
            with self.assertRaises(ValueError):
                restarted.reference_binding(PILOT)
            (path / "invoice.xml").write_bytes(invoice().replace(b"DEMO", b"CHANGED"))
            with self.assertRaises(ValueError):
                self.pilot(path)
