import base64
from datetime import datetime, timedelta, timezone
from email.message import Message
from importlib.util import find_spec
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

from adapters.iran_invoice_inquiry import FAILED, SUCCESS
from adapters.iran_invoice_live import TaxpayerInvoices, invoice_binding, live_reference
from adapters.submission_status import SubmissionStatusError


class IranLiveInquiryTest(unittest.TestCase):
    def setUp(self):
        self.fiscal = "TEST00"
        self.uid, self.assigned = str(uuid4()), str(uuid4())
        self.start, self.end = "2024-01-03T00:00:00Z", "2024-01-03T23:59:59Z"
        self.reference = "|".join(("live", "prod", self.fiscal, self.uid, self.assigned, self.start, self.end))

    def test_sandbox_or_oversized_window_cannot_be_routed_to_production(self):
        for bad in (self.reference.replace("|prod|", "|test|"), self.reference.replace(self.end, self.start),
                    self.reference.replace(self.end, "2024-02-01T00:00:00Z")):
            with self.assertRaises(ValueError):
                live_reference(bad)
        saved = "|".join(("prod", "invoice", self.fiscal, self.uid, self.assigned, "a" * 64))
        self.assertEqual(invoice_binding(self.reference), invoice_binding(saved))

    def test_archive_reopens_offline_for_the_original_case_and_verified_result(self):
        with tempfile.TemporaryDirectory() as private:
            config = {"example": self.reference}
            reader = TaxpayerInvoices(config, private)
            self.assertFalse(reader.confirms_archive(self.reference, FAILED))
            reader.observe(self.reference, FAILED)
            with patch("adapters.iran_invoice_live.get_json", side_effect=AssertionError("unexpected network read")):
                reopened = TaxpayerInvoices(config, private)
                self.assertTrue(reopened.confirms_archive(self.reference, FAILED))
                self.assertFalse(reopened.confirms_archive(self.reference, SUCCESS))
                self.assertFalse(reopened.confirms_archive(self.reference.replace(self.uid, str(uuid4())), FAILED))

    @unittest.skipUnless(find_spec("cryptography"), "Install cryptography to sign the v2 read request.")
    def test_two_fixed_gets_verify_nonce_signature_and_invoice_binding(self):
        from cryptography import x509
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import padding, rsa

        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        name = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "Synthetic test issuer")])
        now = datetime.now(timezone.utc)
        cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
                .serial_number(1).not_valid_before(now - timedelta(days=1)).not_valid_after(now + timedelta(days=1))
                .sign(key, hashes.SHA256()))
        with tempfile.TemporaryDirectory() as private:
            cert_file, key_file = Path(private) / "cert.pem", Path(private) / "key.pem"
            cert_file.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
            key_file.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                                   serialization.BestAvailableEncryption(b"fixture-only")))
            calls = []
            nonce = str(uuid4())
            reply = {"uid": self.uid, "referenceNumber": self.assigned, "fiscalId": self.fiscal,
                     "packetType": "receive_invoice_confirm", "status": "FAILED", "sign": "",
                     "data": {"success": False, "error": [{"errorType": "ERROR"}]}}
            test = self

            class Transport:
                def __init__(self, host, timeout):
                    test.assertEqual(host, "tp.tax.gov.ir")
                    self.headers = Message()
                    self.headers["Content-Type"] = "application/json"
                    self.status = 200

                def request(self, method, path, headers):
                    test.assertEqual(method, "GET")
                    calls.append(path)
                    if path == "/requestsmanager/api/v2/nonce?timeToLive=20":
                        test.assertNotIn("Authorization", headers)
                        self.raw = json.dumps({"nonce": nonce}).encode()
                        return
                    parts = urlsplit(path)
                    test.assertEqual(parts.path, "/requestsmanager/api/v2/inquiry-by-reference-id")
                    test.assertEqual(parse_qs(parts.query), {"referenceIds": [test.assigned],
                                     "start": [test.start[:-1] + ".000000000+00:00"], "end": [test.end[:-1] + ".000000000+00:00"]})
                    head, body, signature = headers["Authorization"].removeprefix("Bearer ").split(".")
                    def decode(segment):
                        return base64.urlsafe_b64decode(segment + "=" * (-len(segment) % 4))
                    protected = json.loads(decode(head))
                    test.assertEqual((protected["alg"], protected["crit"]), ("RS256", ["sigT"]))
                    test.assertEqual(base64.b64decode(protected["x5c"][0]), cert.public_bytes(serialization.Encoding.DER))
                    test.assertEqual(json.loads(decode(body)), {"nonce": nonce, "clientId": test.fiscal})
                    cert.public_key().verify(decode(signature), (head + "." + body).encode(), padding.PKCS1v15(), hashes.SHA256())
                    self.raw = json.dumps([reply]).encode()

                def getresponse(self):
                    return self
                def __enter__(self):
                    return self
                def __exit__(self, *exc):
                    pass
                def read(self, size):
                    return self.raw[:size]
                def close(self):
                    pass

            with patch.dict("os.environ", {"GOVAPI_IR_REQUEST_KEY_PASSWORD": "fixture-only",
                                          "GOVAPI_IR_REQUEST_CERT_FILE": str(cert_file), "GOVAPI_IR_REQUEST_KEY_FILE": str(key_file)}), \
                    patch("adapters.iran_invoice_live.HTTPSConnection", Transport):
                reader = TaxpayerInvoices({"my-invoice": self.reference})
                first = reader.status(self.reference)
                self.assertEqual((first["state"], first["environment"], first["retrieval"]), (FAILED, "prod", "live"))
                for private_value in (self.uid, self.assigned, nonce):
                    self.assertNotIn(private_value, json.dumps(first))
                nonce = str(uuid4())
                reply["uid"] = str(uuid4())
                with self.assertRaises(SubmissionStatusError):
                    reader.status(self.reference)
                self.assertEqual(len(calls), 4)
