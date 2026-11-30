import base64
import hmac
import os
from copy import deepcopy
from datetime import datetime
from secrets import token_hex
import unittest
from unittest.mock import patch

from adapters import philippines_eis as eis
from adapters.philippines_gppb import PhilippinePublicRecord
from adapters.submission_status import SubmissionStatusError


class EISInquiryTest(unittest.TestCase):
    def setUp(self):
        self.account = "T" + token_hex(4)[:7].upper()
        self.user = "fixture-" + token_hex(3)
        self.submit = self.account + "-20260115-" + token_hex(6)
        self.uid = "20260113" + self.account + token_hex(4).upper()
        self.ack = "BIR-20260115123740-" + token_hex(3)[:5].upper()
        self.ref = f"eis:{self.submit}|{self.ack}|{self.uid}"
        self.data = {"accreditationId": self.account, "userId": self.user, "refSubmitId": self.submit,
                     "ackId": self.ack, "responseDtm": "2026-01-15T12:40:00", "processStatusCode": "01",
                     "totalCountQuantity": 1, "successCountQuantity": 1, "failCountQuantity": 0,
                     "processedDocuments": [{"invoiceUid": self.uid, "resultStatusCode": "SUC001"}]}

    def read(self, data):
        return eis.read_result({"status": "1", "data": data}, self.submit, self.ack, self.uid, self.account, self.user)

    def test_signed_test_get_and_no_identifiers_in_output(self):
        key = token_hex(16)
        env = {"GOVAPI_PH_EIS_" + keyname: value for keyname, value in (
            ("ACCREDITATION_ID", self.account), ("USER_ID", self.user), ("APPLICATION_ID", "test-app"),
            ("AUTH_TOKEN", token_hex(16)), ("SESSION_KEY", key))}
        with patch.dict(os.environ, env), patch.object(eis, "inquiry", return_value={"status": "1", "data": self.data}) as transport:
            public = PhilippinePublicRecord().status(self.ref)
            path, headers = transport.call_args.args
            self.assertEqual(path, "/api/invoice_result/" + self.submit)
            datetime.strptime(headers["datetime"], "%Y%m%d%H%M%S")
            expected = hmac.digest(key.encode(), (headers["datetime"]+"GET"+path).encode(), "sha256")
            self.assertEqual(headers["authorization"], "Bearer "+base64.b64encode(expected).decode())
            self.assertEqual(public["result_stage"], "verified")
            self.assertEqual(public["response_time_local"], self.data["responseDtm"])
            self.assertTrue(all(value not in str(public) for value in [self.ack, self.uid, self.account, self.user, key]))
            original = eis.binding(self.ref)
            with patch.dict(os.environ, {"GOVAPI_PH_EIS_USER_ID": self.user + "2"}):
                self.assertNotEqual(eis.binding(self.ref), original)

    def test_processing_and_unavailable_are_submission_results(self):
        pending = {k: v for k, v in self.data.items() if k not in ("processedDocuments", "totalCountQuantity",
                                                                  "successCountQuantity", "failCountQuantity")}
        pending["processStatusCode"] = "02"
        self.assertEqual(self.read(pending)["result_stage"], "processing")
        self.assertEqual(self.read(dict(pending, totalCountQuantity=1, successCountQuantity=0, failCountQuantity=0))["result_stage"], "processing")
        self.assertEqual(self.read(dict(pending, processStatusCode="03", failReasonStatusCode="FRS002"))["result_stage"], "unavailable")
        with self.assertRaises(SubmissionStatusError):
            self.read(dict(pending, processedDocuments=[{}]))

    def test_verification_failure_and_unrecognised_result(self):
        data = deepcopy(self.data)
        data.update(successCountQuantity=0, failCountQuantity=1)
        data["processedDocuments"][0]["resultStatusCode"] = "SYN004"
        self.assertEqual(self.read(data)["result_stage"], "failed")
        data["processedDocuments"][0]["resultStatusCode"] = "UNRECOGNIZED"
        with self.assertRaises(SubmissionStatusError):
            self.read(data)

    def test_case_identity_cardinality_and_type(self):
        for field, value in [("userId", "unrelated"), ("refSubmitId", "unrelated"), ("ackId", "unrelated"),
                             ("accreditationId", "unrelated"), ("processedDocuments", [self.data["processedDocuments"][0]] * 2),
                             ("processedDocuments", [{"invoiceUid":"other","resultStatusCode":"SUC001"}]),
                             ("successCountQuantity", True), ("responseDtm", "2026-01-15T12:40:00Z")]:
            with self.subTest(field=field), self.assertRaises(SubmissionStatusError):
                self.read(dict(self.data, **{field:value}))
        with self.assertRaises(ValueError):
            eis.selected(self.ref.replace(self.account, "DIFFACCT", 1))
