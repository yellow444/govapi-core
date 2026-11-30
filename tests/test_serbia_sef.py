from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from adapters.serbia_sef import SefStatus, SubmissionStatusError, daily_changes, invoice_binding
from adapters.serbia_sef_pilot import NS, PILOT, SefPilot


SUPPLIER, CUSTOMER = "1" * 9, "2" * 9
STAMP = "2025-02-03T09:10:11.1234567"


def example():
    def party(role, number):
        return (f"<a:{role}><a:Party><c:EndpointID schemeID='9948'>{number}</c:EndpointID><a:PartyTaxScheme>"
                f"<c:CompanyID>RS{number}</c:CompanyID></a:PartyTaxScheme></a:Party></a:{role}>")
    namespaces = " ".join(f"xmlns:{key}='{uri}'" for key, uri in NS.items())
    return (f"<i:Invoice {namespaces}><c:ID>SYNTHETIC</c:ID><c:IssueDate>2025-02-02</c:IssueDate>"
            "<c:InvoiceTypeCode>380</c:InvoiceTypeCode><c:DocumentCurrencyCode>RSD</c:DocumentCurrencyCode>"
            + party("AccountingSupplierParty", SUPPLIER) + party("AccountingCustomerParty", CUSTOMER)
            + "<a:LegalMonetaryTotal><c:PayableAmount currencyID='RSD'>8.00</c:PayableAmount></a:LegalMonetaryTotal>"
              "<a:InvoiceLine><c:ID>1</c:ID><c:InvoicedQuantity unitCode='H87'>1</c:InvoicedQuantity>"
              "<c:LineExtensionAmount currencyID='RSD'>8</c:LineExtensionAmount><a:Item><c:Name>Test</c:Name></a:Item>"
              "<a:Price><c:PriceAmount currencyID='RSD'>8</c:PriceAmount></a:Price></a:InvoiceLine></i:Invoice>").encode()


class SefTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.input = self.folder / "invoice.xml"
        self.input.write_bytes(example())

    def pilot(self):
        return SefPilot("fixture", self.folder, SUPPLIER, CUSTOMER)

    def test_daily_search_filters_issuer_feed_and_preserves_precision(self):
        invoice = {"salesInvoiceId": 12, "eventId": 6, "newInvoiceStatus": "Sent", "date": STAMP, "comment": "private"}
        with patch("adapters.serbia_sef.get_json", return_value={"InvoiceId":12, "Status":"Approved"}), \
             patch("adapters.serbia_sef.daily_changes") as search:
            self.assertEqual(SefStatus("fixture").status("12"), {"state":"Approved", "events":[]})
            search.assert_not_called()
            search.return_value = [{"salesInvoiceId":13}, invoice, invoice,
                                   {"SalesInvoiceId":12, "EventId":7, "NewInvoiceStatus":"Sent", "Date":STAMP}]
            events = SefStatus("fixture").status("12|2025-02-03")["events"]
            self.assertEqual([item["timestamp"] for item in events], [STAMP, STAMP])
            self.assertNotEqual(events[0]["key"], events[1]["key"])
            for bad in ({"newInvoiceStatus":"Invalid"}, {"date":STAMP.replace("02-03", "02-04")}, {"EventId":6},
                        {"date":None}, {"eventId":True}, {"salesInvoiceId":"12"}):
                with self.subTest(bad=bad), self.assertRaises(SubmissionStatusError):
                    search.return_value = [invoice, {**invoice, **bad}]
                    SefStatus("fixture").status("12|2025-02-03")

    def test_concurrent_submission_and_verified_readback(self):
        pilot = self.pilot()
        with patch("adapters.serbia_sef_pilot.request", return_value=b'{"salesInvoiceId":12}') as exchange:
            with ThreadPoolExecutor(max_workers=2) as pool:
                list(pool.map(lambda _: pilot.send_one(), range(2)))
            self.assertEqual(exchange.call_count, 1)
            self.assertIn("sendToCir=No", exchange.call_args.args[2])
            self.assertIn("requestId=", exchange.call_args.args[2])
            self.assertEqual(exchange.call_args.args[3], example())
            exchange.return_value = example()
            with patch("adapters.serbia_sef.get_json", return_value={"invoiceId":12, "status":"Sent"}):
                self.assertEqual(self.pilot().status(PILOT)["state"], "Sent")
            for before, after in ((b"SYNTHETIC", b"OTHER"), (b"8.00", b"8.01"), (b">Test<", b">Other<")):
                exchange.return_value = example().replace(before, after)
                with self.assertRaises(SubmissionStatusError):
                    pilot.status(PILOT)
            self.assertEqual(pilot.reference_binding(PILOT), invoice_binding("12|2025-02-03"))

    def test_dropped_reply_is_not_replayed_after_restart(self):
        with patch("adapters.serbia_sef_pilot.request", side_effect=OSError) as exchange:
            self.assertIn("unconfirmed", self.pilot().send_one()["state"])
            self.pilot().send_one()
            self.assertEqual(self.pilot().status(PILOT)["state"], "Outcome unconfirmed")
            self.assertEqual(exchange.call_count, 1)
        self.input.write_bytes(example().replace(b"SYNTHETIC", b"ANOTHER"))
        with self.assertRaises(ValueError):
            self.pilot()

    def test_wrong_recipient_or_document_is_rejected_before_journaling(self):
        public_body = b"<a:PartyIdentification><c:ID>JBKJS" + b"1"*5 + b"</c:ID></a:PartyIdentification>"
        for data in (example().replace(CUSTOMER.encode(), b"3"*9), example().replace(b"</a:Party>",public_body+b"</a:Party>"),
                     b"<!DOCTYPE Invoice>"+example(), b"<Invoice/>"):
            self.input.write_bytes(data)
            with self.assertRaises(ValueError):
                self.pilot()
        self.assertFalse((self.folder/"sef-demo.sqlite3").exists())

    def test_future_day_never_queries_the_provider(self):
        with patch("adapters.serbia_sef.HTTPSConnection") as transport, self.assertRaises(SubmissionStatusError):
            daily_changes("fixture", date.max)
        transport.assert_not_called()
