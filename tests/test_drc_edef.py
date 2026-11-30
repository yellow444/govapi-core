from copy import deepcopy
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from adapters import drc_edef as cd
from adapters.fiscal_test_sale import CREATED, PENDING, CREATE_UNKNOWN, CONFIRM_UNKNOWN
from adapters.submission_status import SubmissionStatusError


class EdefSaleTests(TestCase):
    def setUp(self):
        root = TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.client = cd.EdefTest(root.name, "fixture-nif", "XX" + "1" * 8 + "-1", "TEST-SFE", "fixture-token")
        self.writes = []
        self.uid = "test-uid"
        self.rate = 0
        self.mutate = lambda x: x
        self.missing = None

        def exchange(token, method, path, body=None):
            self.assertEqual(token, "fixture-token")
            if path == "/edef/api/info/taxGroups" and method == "GET":
                return {"a": self.rate}
            if path == cd.BASE and method == "GET":
                pending = [{"uid": self.uid}] if self.writes else []
                return {"status": True, "nif": self.client.issuer, "nim": self.client.device,
                        "pendingRequestsCount": len(pending), "pendingRequestsList": pending}
            if method in ("POST", "PUT"):
                self.writes.append(method)
                if self.missing == method:
                    raise SubmissionStatusError("Simulated unconfirmed write")
            if path == cd.BASE and method == "POST":
                self.request = body
                return {"total": 100, "vtotal": 0, "uid": self.uid}
            if path == f"{cd.BASE}/{self.uid}" and method == "GET":
                return self.mutate({**deepcopy(self.request), "totals": {"total": 100, "vtotal": 0, "uid": self.uid}})
            if path == f"{cd.BASE}/{self.uid}/confirm" and method == "PUT":
                self.assertEqual(body, {"total": 100, "vtotal": 0})
                return {"nim": self.client.device, "dateTime": "31/01/2099 01:02:03",
                        "qrCode": "synthetic", "codeDEFDGI": "-".join(["TEST"] * 6), "counters": "1/1 FV"}
            self.fail("Unexpected method or path")
        transport = patch.object(cd, "exchange", side_effect=exchange)
        transport.start()
        self.addCleanup(transport.stop)

    def test_pending_details_before_confirmation(self):
        self.rate = 1
        with self.assertRaises(SubmissionStatusError):
            self.client.draft()
        self.assertEqual(self.writes, [])
        self.rate = 0
        self.assertEqual(self.client.draft()["state"], CREATED)
        self.assertEqual(self.client.status(cd.PILOT)["state"], PENDING)
        for key, value in (("nif", "another"), ("isf", "another"), ("rn", "another"), ("type", "FT"),
                           ("operator", {"name": "another"}), ("client", {"name": "another"}),
                           ("items", [{**self.request["items"][0], "quantity": True}]),
                           ("payment", [{"name": "ESPECES", "amount": 1}]), ("secElements", {"nim": "old"}),
                           ("totals", {"uid": self.uid, "total": 100, "vtotal": True}),
                           ("totals", {"uid": "unrelated", "total": 100, "vtotal": 0})):
            with self.subTest(field=key):
                self.mutate = lambda original: {**original, key: value}
                with self.assertRaises(ValueError):
                    self.client.confirm()
                self.assertEqual(self.writes, ["POST"])
        self.mutate = lambda original: original
        self.assertEqual(self.client.confirm()["state"], cd.CONFIRMED)
        self.assertEqual(self.client.confirm()["state"], cd.CONFIRMED)
        self.assertEqual(self.writes, ["POST", "PUT"])
        self.assertEqual(len(self.client.archive_binding()), 64)

    def test_create_unknown_preserves_one_attempt(self):
        self.missing = "POST"
        self.assertEqual(self.client.draft()["state"], CREATE_UNKNOWN)
        self.assertEqual(self.client.draft()["state"], CREATE_UNKNOWN)
        self.assertEqual(self.writes, ["POST"])

    def test_finalize_unknown_preserves_one_attempt(self):
        self.client.draft()
        self.missing = "PUT"
        self.assertEqual(self.client.confirm()["state"], CONFIRM_UNKNOWN)
        self.assertEqual(self.client.confirm()["state"], CONFIRM_UNKNOWN)
        self.assertEqual(self.writes, ["POST", "PUT"])
        with self.assertRaises(ValueError):
            self.client.archive_binding()
