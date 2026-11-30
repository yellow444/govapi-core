from datetime import datetime, timedelta, timezone
from http.client import HTTPSConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.util import find_spec
import json
import os
from pathlib import Path
import secrets
import ssl
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from adapters.lesotho_lekuka_file import HOST, STATES, file_selection, read_file_status
from adapters.submission_status import SubmissionStatusError


class LekukaFileTests(unittest.TestCase):
    def test_scoped_device_and_dates(self):
        prefix = "file|test|6|local:abc|1|2|"
        self.assertEqual(file_selection(prefix + "2024-01-01|2024-04-09")[:4], (6, "local:abc", 1, 2))
        for ref in (prefix + "2024-01-01|2024-04-10", prefix + "2024-04-10|2024-01-01",
                    prefix.replace("|test|", "|prod|") + "2024-01-01|2024-01-01",
                    prefix.replace("local:abc", "line\nfeed") + "2024-01-01|2024-01-01"):
            with self.assertRaises(ValueError):
                file_selection(ref)

    @unittest.skipUnless(find_spec("cryptography"), "Install cryptography to generate temporary TLS identities.")
    def test_own_device_certificate_and_one_correlated_status_over_mutual_tls(self):
        from cryptography import x509
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import rsa
        from cryptography.x509.oid import NameOID

        with TemporaryDirectory() as directory:
            root = Path(directory)
            now = datetime.now(timezone.utc)
            def identity(common_name, issuer=None):
                key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
                name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, common_name)])
                cert = (x509.CertificateBuilder().subject_name(name).public_key(key.public_key())
                        .issuer_name(issuer[0].subject if issuer else name).serial_number(x509.random_serial_number())
                        .not_valid_before(now-timedelta(days=1)).not_valid_after(now+timedelta(days=1))
                        .add_extension(x509.BasicConstraints(ca=not issuer, path_length=None), critical=True)
                        .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
                        .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(
                            (issuer[1] if issuer else key).public_key()), critical=False)
                        .add_extension(x509.KeyUsage(digital_signature=True, content_commitment=False,
                            key_encipherment=bool(issuer), data_encipherment=False, key_agreement=False,
                            key_cert_sign=not issuer, crl_sign=not issuer, encipher_only=False, decipher_only=False),
                            critical=True))
                if common_name == "localhost":
                    cert = cert.add_extension(x509.SubjectAlternativeName([x509.DNSName("localhost")]), critical=False)
                cert = cert.sign(issuer[1] if issuer else key, hashes.SHA256())
                certificate, private = root/(common_name+".pem"), root/(common_name+".key")
                certificate.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
                private.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                                      serialization.NoEncryption()))
                return cert, key, certificate, private

            ca = identity("test-ca")
            server_identity, device = identity("localhost", ca), identity("device", ca)
            operation = "upload:" + secrets.token_hex(8)
            reference = f"file|test|7|{operation}|1|2|2024-01-01|2024-01-02"
            row = {"operationId": operation, "deviceId": 7, "dayNo": 1, "fileSequence": 2,
                   "fileProcessingStatus": "WaitingForPreviousFile", "ipAddress": "private-device-address"}
            reply = {"total": 1, "rows": [row]}
            requests = []
            class Handler(BaseHTTPRequestHandler):
                def do_GET(self):
                    requests.append((self.path, self.headers, self.connection.getpeercert(binary_form=True)))
                    body = json.dumps(reply).encode()
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                def log_message(self, fmt, *args):
                    pass

            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.load_cert_chain(server_identity[2], server_identity[3])
            ctx.load_verify_locations(cafile=ca[2])
            ctx.verify_mode = ssl.CERT_REQUIRED
            with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as httpd:
                httpd.socket = ctx.wrap_socket(httpd.socket, server_side=True)
                worker = Thread(target=httpd.serve_forever, daemon=True)
                worker.start()
                try:
                    def connect(host, port, *, timeout, context):
                        self.assertEqual((host, port), (HOST, 8443))
                        context.load_verify_locations(cafile=ca[2])
                        return HTTPSConnection("localhost", httpd.server_port, timeout=timeout, context=context)
                    settings = {"GOVAPI_LS_DEVICE_CERT_FILE": str(device[2]), "GOVAPI_LS_DEVICE_KEY_FILE": str(device[3]),
                                "GOVAPI_LS_DEVICE_MODEL": "Synthetic Model", "GOVAPI_LS_DEVICE_VERSION": "1.0"}
                    with patch.dict(os.environ, settings), patch("adapters.lesotho_lekuka_file.HTTPSConnection", connect):
                        for code in STATES:
                            row["fileProcessingStatus"] = code
                            result = read_file_status(reference)
                            self.assertEqual(result["state"], STATES[code])
                            self.assertNotIn(operation, json.dumps(result))
                            self.assertNotIn("private-device-address", json.dumps(result))
                        for key, wrong in (("deviceId", 8), ("dayNo", 2), ("fileSequence", 1),
                                           ("operationId", "another-upload"), ("fileProcessingStatus", "Approved")):
                            with patch.dict(row, {key: wrong}), self.assertRaises(SubmissionStatusError):
                                read_file_status(reference)
                        for extra in ({"rows": []}, {"total": 2}, {"rows": [row, row]}):
                            with patch.dict(reply, extra), self.assertRaises(SubmissionStatusError):
                                read_file_status(reference)
                    for target, headers, peer in requests:
                        parts = urlsplit(target)
                        self.assertEqual(parts.path, "/Device/v1/7/SubmittedFileList")
                        self.assertEqual(parse_qs(parts.query), {"OperationID": [operation], "Limit": ["2"],
                            "FileUploadedFrom": ["2024-01-01T00:00:00"], "FileUploadedTill": ["2024-01-02T23:59:59.9999999"]})
                        self.assertEqual(headers["DeviceModelName"], "Synthetic Model")
                        self.assertEqual(headers["DeviceModelVersion"], "1.0")
                        self.assertEqual(peer, device[0].public_bytes(serialization.Encoding.DER))
                finally:
                    httpd.shutdown()
                    worker.join()
