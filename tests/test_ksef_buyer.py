import base64
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from adapters.ksef_buyer import KIND, NS, SOURCE, STATE
from adapters.provider_status import ProviderStatusError, ProviderStatuses
from serve import BellExport


class BuyerTest(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.seller, self.buyer = "1" * 10, "2" * 10
        self.number = self.seller + "-20260701-ABCDEFABCDEF-00"
        self.selector = "buyer:" + self.number
        self.original = f"""<Faktura xmlns="{NS['f']}">
<Naglowek><KodFormularza kodSystemowy="FA (3)" wersjaSchemy="1-0E">FA</KodFormularza></Naglowek>
<Podmiot1><DaneIdentyfikacyjne><NIP>{self.seller}</NIP></DaneIdentyfikacyjne></Podmiot1>
<Podmiot2><DaneIdentyfikacyjne><NIP>{self.buyer}</NIP></DaneIdentyfikacyjne></Podmiot2>
<Fa><P_1>2026-06-30</P_1><P_2>SYNTHETIC</P_2></Fa></Faktura>""".encode()
        digest = base64.b64encode(hashlib.sha256(self.original).digest()).decode()
        (self.directory / "original.xml").write_bytes(self.original)
        for name, value in (("seller-nip.txt", self.seller), ("buyer-nip.txt", self.buyer),
                            ("original.sha256", digest)):
            (self.directory / name).write_text(value, encoding="ascii")
        self.set_token(self.buyer)
        self.row = {"ksefNumber": self.number, "seller": {"nip": self.seller},
                    "buyer": {"identifier": {"type": "Nip", "value": self.buyer}},
                    "invoiceNumber": "SYNTHETIC", "invoiceHash": digest, "issueDate": "2026-06-30",
                    "formCode": {"systemCode": "FA (3)", "schemaVersion": "1-0E", "value": "FA"}}
        self.reply = {"invoices": [self.row], "hasMore": False, "isTruncated": False}
        self.download = self.original
        self.config = self.directory / "cases.json"
        self.config.write_text(json.dumps({"pl": {"my-buyer": self.selector}}))
        self.manifests = {"pl": {"status_adapter": "edoreczenia-int-task"}}
        self.addCleanup(patch.stopall)
        patch.dict("os.environ", {"GOVAPI_PL_BUYER_DIR": str(self.directory)}).start()
        self.client = ProviderStatuses(self.config, self.manifests)
        self.request = patch("adapters.ksef_buyer.request", side_effect=self.respond).start()

    def set_token(self, party):
        claims = base64.urlsafe_b64encode(json.dumps({"cit": "Nip", "civ": party}).encode()).rstrip(b"=")
        (self.directory / "buyer.token").write_bytes(b"unit." + claims + b".unit")

    def respond(self, token, path, media_type, criteria=None):
        if criteria is not None:
            self.assertEqual(path, "/v2/invoices/query/metadata?pageOffset=0&pageSize=10")
            self.assertEqual(media_type, "application/json")
            self.assertEqual(criteria["subjectType"], "Subject2")
            self.assertEqual(criteria["ksefNumber"], self.number)
            self.assertEqual(criteria["dateRange"]["dateType"], "Invoicing")
            return json.dumps(self.reply).encode()
        self.assertEqual((path, media_type), ("/v2/invoices/ksef/" + self.number, "application/xml"))
        return self.download

    def test_status_and_bell_readback(self):
        safe = {"kind": KIND, "state": STATE, "source": SOURCE, "environment": "test", "events": []}
        self.assertEqual(self.client.status("pl", "my-buyer"), safe)
        watched = self.client.status("pl", "my-buyer", watch=True)
        self.assertEqual(set(watched), set(safe) | {"country", "binding"})
        feed = {"schema": 1, "country": "pl", "organization": "one", "environment": "test",
                "case_binding": ["my-buyer", watched["binding"]],
                "items": [{"id": "ksef-buyer:my-buyer:available", "subject": "my-buyer · " + STATE,
                           "received_at": "2026-07-01T12:00:00+00:00"}]}
        archive = self.directory / "feed.json"
        archive.write_text(json.dumps(feed))
        (self.directory / "buyer.token").unlink()
        source = self.client.providers["pl"]
        self.assertEqual(len(BellExport(archive, pl_provider=source).read()["items"]), 1)
        self.request.assert_called()
        source[3]["my-buyer"] = self.selector[:-2] + "FF"
        with self.assertRaises(ValueError):
            BellExport(archive, pl_provider=source)
        with self.assertRaises(ValueError):
            BellExport(archive)

    def test_incomplete_or_wrong_provider_metadata(self):
        for key, bad in (("seller", {"nip": self.buyer}), ("buyer", {"identifier": {"type": "Nip", "value": self.seller}}),
                         ("invoiceNumber", "DIFFERENT"), ("ksefNumber", "DIFFERENT"), ("invoiceHash", "wrong"),
                         ("issueDate", "2026-07-01"), ("formCode", {"value": "FA"})):
            with self.subTest(key=key), patch.dict(self.row, {key: bad}):
                with self.assertRaises(ProviderStatusError):
                    self.client.status("pl", "my-buyer")
        for key, bad in (("invoices", [self.row, self.row]), ("hasMore", True), ("isTruncated", True)):
            with self.subTest(key=key), patch.dict(self.reply, {key: bad}):
                with self.assertRaises(ProviderStatusError):
                    self.client.status("pl", "my-buyer")
        self.assertFalse(any(len(call.args) == 3 for call in self.request.call_args_list))

    def test_requires_buyer_context_and_byte_exact_xml(self):
        self.set_token(self.seller)
        with self.assertRaises(ProviderStatusError):
            self.client.status("pl", "my-buyer")
        self.request.assert_not_called()
        self.set_token(self.buyer)
        self.download += b"\n"
        with self.assertRaises(ProviderStatusError):
            self.client.status("pl", "my-buyer")
        (self.directory / "original.xml").write_bytes(self.download)
        self.request.reset_mock()
        with self.assertRaises(ProviderStatusError):
            self.client.status("pl", "my-buyer")
        self.request.assert_not_called()

    def test_preserves_int_dispatch_in_a_mixed_configuration(self):
        self.config.write_text(json.dumps({"pl": {"my-buyer": self.selector, "my-dispatch": "demo-task"}}))
        with patch.dict("os.environ", {"GOVAPI_PL_STATUS_TOKEN": "test", "GOVAPI_PL_STATUS_MAILBOX": "AE:PL-00000-00000-ABCDE-00"}):
            mixed = ProviderStatuses(self.config, self.manifests)
        with patch("adapters.submission_status.get_json", return_value={"messageTaskStatus": "PENDING"}):
            self.assertEqual(mixed.status("pl", "my-dispatch"), {"kind": "dispatch task", "state": "PENDING", "events": []})
            with self.assertRaises(ProviderStatusError):
                mixed.status("pl", "my-dispatch", watch=True)
        self.assertEqual(mixed.status("pl", "my-buyer")["state"], STATE)
