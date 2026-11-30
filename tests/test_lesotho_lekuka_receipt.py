import base64
from datetime import datetime, timezone
from hashlib import sha256
from importlib.util import find_spec
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from adapters import lesotho_lekuka_receipt as ls
from adapters.submission_status import SubmissionStatusError


def b64(value):
    return base64.b64encode(value).decode()


def write(directory, filename, data):
    raw = json.dumps(data).encode()
    (directory / filename).write_bytes(raw)
    return sha256(raw).hexdigest()


def fixture(directory):
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding, rsa
    from cryptography.x509.oid import NameOID

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Software specimen signer")])
    start = datetime(2095, 1, 1, tzinfo=timezone.utc)
    end = datetime(2097, 1, 1, tzinfo=timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
            .serial_number(47).not_valid_before(start).not_valid_after(end)
            .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
            .add_extension(x509.KeyUsage(True, False, False, False, False, False, False, None, None), critical=True)
            .sign(key, hashes.SHA256()))
    write(directory, "signer.json", {"certificate": [cert.public_bytes(serialization.Encoding.PEM).decode()]})
    device_signature = b64(b"synthetic-device-signature")
    signed_on = "2096-07-12T14:06:01"
    receipt_id = 987654
    fields = (device_signature + str(receipt_id) + signed_on).encode()
    digest = sha256(fields).digest()
    request = {"receipt": {"invoiceNo": "SYNTHETIC-INVOICE", "receiptGlobalNo": 33,
                           "receiptDeviceSignature": {"signature": device_signature, "hash": b64(sha256(b"device").digest())}}}
    response = {"operationID": "synthetic-operation", "receiptID": receipt_id, "serverDate": signed_on,
                "receiptServerSignature": {"certificateThumbprint": cert.fingerprint(hashes.SHA1()).hex(),
                                           "hash": b64(digest), "signature": b64(key.sign(fields, padding.PKCS1v15(), hashes.SHA256()))}}
    return request, response


def reference(directory, request, response):
    a = write(directory, "selected.request.json", request)
    b = write(directory, "selected.response.json", response)
    return f"receipt|specimen|selected|987654|{a}|{b}"


@unittest.skipUnless(find_spec("cryptography"), "Install cryptography to verify fiscal signatures.")
class LekukaReceiptTests(unittest.TestCase):
    def setUp(self):
        private = tempfile.TemporaryDirectory()
        self.addCleanup(private.cleanup)
        self.directory = Path(private.name).resolve()
        settings = {"GOVAPI_LS_RECEIPT_DIR": str(self.directory), "GOVAPI_LS_SPECIMEN_SIGNER_FILE": str(self.directory / "signer.json"),
                    "GOVAPI_LS_PROD_SIGNER_FILE": str(self.directory / "signer.json")}
        self.env = patch.dict(os.environ, settings)
        self.env.start()
        self.addCleanup(self.env.stop)
        self.request, self.response = fixture(self.directory)

    def test_signed_acknowledgement_and_separate_unsigned_warnings(self):
        self.response["validationErrors"] = [{"validationErrorDescription": "private text"}]
        selected = reference(self.directory, self.request, self.response)
        result = ls.LekukaStatus().status(selected)
        self.assertEqual(result["state"], ls.LS_SPECIMEN)
        self.assertEqual(result["server_signed_local"], self.response["serverDate"])
        self.assertEqual(result["events"], [])
        self.assertFalse(any(value in str(result) for value in ("private text", "987654", "SYNTHETIC-INVOICE", "synthetic-operation")))
        original = ls.binding(selected)
        self.response["operationID"] = "new-operation-after-retry"
        self.assertEqual(ls.binding(reference(self.directory, self.request, self.response)), original)
        self.request["receipt"]["receiptDeviceSignature"]["signature"] = b64(b"different invoice")
        with self.assertRaises(SubmissionStatusError):
            ls.LekukaStatus().status(reference(self.directory, self.request, self.response))

    def test_modified_signatures_certificate_and_wrong_environment(self):
        selected = reference(self.directory, self.request, self.response)
        with self.assertRaises(SubmissionStatusError):
            ls.LekukaStatus().status(selected.replace("specimen", "prod"))
        with self.assertRaises(SubmissionStatusError):
            ls.LekukaStatus().status(selected.replace("987654", "999999"))
        for field in ("signature", "hash", "certificateThumbprint"):
            with self.subTest(field=field):
                edited = json.loads(json.dumps(self.response))
                edited["receiptServerSignature"][field] = b64(bytes(32)) if field != "certificateThumbprint" else "0" * 40
                with self.assertRaises(SubmissionStatusError):
                    ls.LekukaStatus().status(reference(self.directory, self.request, edited))
        fixture(self.directory)
        with self.assertRaises(SubmissionStatusError):
            ls.LekukaStatus().status(reference(self.directory, self.request, self.response))

    def test_hash_example_has_no_signed_receipt_or_binding(self):
        vector = {"receiptDeviceSignature": self.request["receipt"]["receiptDeviceSignature"]["signature"],
                  "receiptID": self.response["receiptID"], "serverDate": self.response["serverDate"],
                  "hash": self.response["receiptServerSignature"]["hash"]}
        digest = write(self.directory, "sample.example.json", vector)
        selected = "hash-example|sample|" + digest
        result = ls.LekukaStatus().status(selected)
        self.assertEqual(result["state"], ls.EXAMPLE)
        self.assertNotIn("server_signed_local", result)
        with self.assertRaises(ValueError):
            ls.binding(selected)
        vector["serverDate"] = "2096-07-12T14:06:02"
        digest = write(self.directory, "sample.example.json", vector)
        with self.assertRaises(SubmissionStatusError):
            ls.LekukaStatus().status("hash-example|sample|" + digest)
