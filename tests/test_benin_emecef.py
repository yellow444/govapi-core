from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from itertools import repeat
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from adapters import benin_emecef as bj
from adapters.submission_status import SubmissionStatusError


class SaleFixture:
    def __init__(self):
        self.ifu = "9" * 13
        self.nim = "TestDevice"
        self.uid = "synthetic-uid"
        self.draft = None
        self.writes = []
        self.pending = []
        self.uid_returned = self.uid
        self.total = bj.AMOUNT
        self.unknown = None

    def exchange(self, token, method, path, body=None):
        if method != "GET":
            self.writes.append(method)
        if self.unknown == method:
            raise SubmissionStatusError("synthetic transport interrupted")
        if method == "GET" and path == bj.BASE:
            return {"status": True, "ifu": self.ifu, "nim": self.nim, "pendingRequestsCount": len(self.pending),
                    "pendingRequestsList": [{"uid": i} for i in self.pending]}
        if method == "POST" and path == bj.BASE:
            self.draft = deepcopy(body)
            self.pending = [self.uid]
            return {"uid": self.uid, "total": self.total}
        if method == "GET" and path == f"{bj.BASE}/{self.uid}":
            return self.draft
        if method == "PUT" and path == f"{bj.BASE}/{self.uid}/confirm" and body is None:
            return {"uid": self.uid_returned, "nim": self.nim, "dateTime": "10/11/2099 12:30:12", "counters": "1/1 FV",
                    "codeMECeFDGI": "-".join(["TEST"] * 6), "qrCode": "ExampleQr"}
        raise AssertionError("Unexpected e-MECeF operation")


class EmecefTests(TestCase):
    def setUp(self):
        self.fixture = SaleFixture()
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        fake = patch.object(bj, "exchange", side_effect=self.fixture.exchange)
        fake.start()
        self.addCleanup(fake.stop)

    def pilot(self, token="synthetic-token"):
        return bj.EmecefTest(self.directory.name, self.fixture.ifu, self.fixture.nim, token)

    def test_two_reserved_operations_and_read_only_restart(self):
        client = self.pilot()
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(lambda c: c.draft(), repeat(client, 3)))
        self.assertEqual(client.status(bj.PILOT)["state"], bj.PENDING)
        self.assertEqual(self.pilot("").status(bj.PILOT)["state"], bj.CREATED)
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(lambda c: c.confirm(), repeat(client, 3)))
        self.assertEqual(self.fixture.writes, ["POST", "PUT"])
        self.assertEqual(self.pilot("").status(bj.PILOT)["state"], bj.CONFIRMED)
        self.assertEqual(client.archive_binding(), self.pilot("").archive_binding())
        with self.assertRaises(ValueError):
            bj.EmecefTest(self.directory.name, "8" * 13, self.fixture.nim, "")
        with self.assertRaises(ValueError):
            client.status("other")

    def test_request_and_return_must_match(self):
        client = self.pilot()
        client.draft()
        with self.assertRaises(ValueError):
            client.archive_binding()
        for key, value in (("ifu", "8" * 13), ("items", []), ("operator", {"name": "other"}),
                           ("client", {"name": "another customer"}), ("reference", "another-sale"), ("payment", [{"amount": 42}])):
            with patch.dict(self.fixture.draft, {key:value}):
                self.assertEqual(client.status(bj.PILOT)["state"], bj.UNVERIFIED)
                with self.assertRaises(ValueError):
                    client.confirm()
        with patch.dict(self.fixture.draft["items"][0], {"code":"different"}), self.assertRaises(ValueError):
            client.confirm()
        self.fixture.pending *= 2
        with self.assertRaises(ValueError):
            client.confirm()
        self.fixture.pending.pop()
        self.fixture.uid_returned = "another"
        self.assertEqual(client.confirm()["state"], bj.CONFIRM_UNKNOWN)
        self.assertEqual(client.confirm()["state"], bj.CONFIRM_UNKNOWN)
        with self.assertRaises(ValueError):
            client.archive_binding()
        self.assertEqual(self.fixture.writes, ["POST", "PUT"])

    def test_unknown_create_and_invalid_total_disable_retry(self):
        self.fixture.unknown = "POST"
        self.assertEqual(self.pilot().draft()["state"], bj.CREATE_UNKNOWN)
        self.assertEqual(self.pilot().draft()["state"], bj.CREATE_UNKNOWN)
        self.assertEqual(self.fixture.writes, ["POST"])
        self.fixture.unknown = None
        self.fixture.total = bj.AMOUNT + 1
        with TemporaryDirectory() as temp:
            p = bj.EmecefTest(temp, self.fixture.ifu, self.fixture.nim, "synthetic-token")
            self.assertEqual(p.draft()["state"], bj.CREATE_UNKNOWN)
            self.assertEqual(p.confirm()["state"], bj.CREATE_UNKNOWN)
        self.assertEqual(self.fixture.writes, ["POST", "POST"])

    def test_invalid_dgi_receipt(self):
        valid = {"nim": self.fixture.nim, "codeMECeFDGI": "-".join(["TEST"] * 6), "counters": "1/1 FV",
                 "qrCode": "Opaque test QR payload", "dateTime": "10/11/2099 12:30:12"}
        self.assertTrue(bj.matched_receipt(valid, self.fixture.nim, self.fixture.uid))
        for field,value in (("uid", "another"), ("nim","other"), ("codeMECeFDGI","missing"), ("qrCode", ""),
                            ("dateTime", "31/02/2099 01:02:03"), ("counters","5/1 FV"), ("counters","1/2 FA")):
            with self.subTest(field=field), patch.dict(valid, {field:value}):
                self.assertFalse(bj.matched_receipt(valid, self.fixture.nim, self.fixture.uid))

    def test_unknown_confirm_does_not_repeat(self):
        p = self.pilot()
        p.draft()
        self.fixture.unknown = "PUT"
        self.assertEqual(p.confirm()["state"], bj.CONFIRM_UNKNOWN)
        self.assertEqual(self.pilot().confirm()["state"], bj.CONFIRM_UNKNOWN)
        self.assertEqual(self.fixture.writes, ["POST", "PUT"])
