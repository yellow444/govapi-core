import base64
from copy import deepcopy
from hashlib import sha256
from importlib.util import find_spec
import json
from pathlib import Path
import tempfile
import unittest
from uuid import uuid4

from adapters.iran_invoice_inquiry import FAILED, SUCCESS, InvoiceInquiry, binding
from adapters.submission_status import SubmissionStatusError


class IranInvoiceInquiryTest(unittest.TestCase):
    def setUp(self):
        private = tempfile.TemporaryDirectory()
        self.addCleanup(private.cleanup)
        self.root = Path(private.name)
        self.uid, self.assigned = str(uuid4()), str(uuid4())
        self.fiscal = "TEST00"
        self.reader = InvoiceInquiry(self.root, self.root / "authority.pem")
        self.row = {"uid": self.uid, "referenceNumber": self.assigned, "fiscalId": self.fiscal,
                    "packetType": "receive_invoice_confirm", "status": "FAILED", "sign": "",
                    "data": {"success": False, "error": [{"errorType": "ERROR", "message": "local description"}]}}
        self.ack = {"timestamp": 1, "result": [{"uid": self.uid, "referenceNumber": self.assigned,
                                                "packetType": None, "data": None}]}

    def retain(self, rows, ack=None):
        def save(filename, body):
            raw = json.dumps(body).encode()
            (self.root / filename).write_bytes(raw)
            return sha256(raw).hexdigest()

        parts = ["specimen", "inquiry", self.fiscal, self.uid, self.assigned, save("inquiry.json", rows)]
        if ack is not None:
            parts.append(save("inquiry.ack.json", ack))
        return "|".join(parts)

    def test_failed_invoice_and_prior_submission_ack_match_the_same_two_identifiers(self):
        ref = self.retain([self.row], self.ack)
        result = self.reader.status(ref)
        self.assertEqual(result["state"], FAILED)
        self.assertIs(result["submission_acknowledged"], True)
        for private in (self.uid, self.assigned, self.fiscal, "local description"):
            self.assertNotIn(private, json.dumps(result))
        ref_without_ack = self.retain([self.row])
        self.assertEqual(binding(ref), binding(ref_without_ack))
        self.assertNotIn("submission_acknowledged", self.reader.status(ref_without_ack))
        (self.root / "inquiry.json").write_text("[]")
        with self.assertRaises(SubmissionStatusError):
            self.reader.status(ref_without_ack)

    def test_duplicate_crossed_and_unrelated_records_fail_closed(self):
        other_uid = {**self.row, "uid": str(uuid4())}
        other_ref = {**self.row, "referenceNumber": str(uuid4())}
        for rows in ([self.row, self.row], [other_uid, other_ref], [dict(self.row, fiscalId="OTHER0")],
                     [dict(self.row, data={"success": True, "error": []})], []):
            with self.subTest(count=len(rows)), self.assertRaises(SubmissionStatusError):
                self.reader.status(self.retain(rows))
        wrong_ack = deepcopy(self.ack)
        wrong_ack["result"][0]["uid"] = str(uuid4())
        with self.assertRaises(SubmissionStatusError):
            self.reader.status(self.retain([self.row], wrong_ack))

    @unittest.skipUnless(find_spec("cryptography"), "Install cryptography to verify successful Iranian invoice receipts.")
    def test_success_requires_a_matching_receipt_signed_by_the_trusted_key(self):
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import padding, rsa

        def encode(value):
            return base64.urlsafe_b64encode(value).rstrip(b"=").decode()

        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        wrong_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        self.reader.signing_key.write_bytes(key.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
        for signer, reference, client, valid in ((key, self.assigned, self.fiscal, True),
                (key, str(uuid4()), self.fiscal, False), (key, self.assigned, "OTHER0", False),
                (wrong_key, self.assigned, self.fiscal, False)):
            with self.subTest(same_reference=reference == self.assigned, same_client=client == self.fiscal, valid=valid):
                header = encode(json.dumps({"alg": "RS256", "sigT": "2024-01-03T08:00:00Z"}).encode())
                body = encode(json.dumps({"referenceNumber": reference, "clientId": client, "taxId": "local-tax-id",
                                          "receivedDate": "2024-01-03T07:59:58Z"}).encode())
                signature = encode(signer.sign(f"{header}.{body}".encode(), padding.PKCS1v15(), hashes.SHA256()))
                row = dict(self.row, status="SUCCESS", sign=f"{header}.{body}.{signature}",
                           data={"success": True, "error": [], "warning": []})
                selected = self.retain([row], self.ack)
                if valid:
                    self.assertEqual(self.reader.status(selected)["state"], SUCCESS)
                else:
                    with self.assertRaises(SubmissionStatusError):
                        self.reader.status(selected)
