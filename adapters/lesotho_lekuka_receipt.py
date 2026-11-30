"""Verify Lesotho's retained online receipt acknowledgement against a trusted RSL signer."""

import base64
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re

from adapters.iran_invoice_inquiry import load_json
from adapters.ocds_archive import unique_fields
from adapters.submission_status import SubmissionStatusError
from public_case_watch import LS_ACK, LS_SPECIMEN, LS_SOURCE, LS_URL


EXAMPLE = "Reproduced the receipt hash example"
STEM = r"[A-Za-z0-9][A-Za-z0-9_-]{0,47}"
DIGEST = r"[0-9a-f]{64}"
RECEIPT = re.compile(rf"receipt\|(test|prod|specimen)\|({STEM})\|([1-9][0-9]{{0,18}})\|({DIGEST})\|({DIGEST})")
VECTOR = re.compile(rf"hash-example\|({STEM})\|({DIGEST})")
SIGNERS = {"test": "GOVAPI_LS_TEST_SIGNER_FILE", "prod": "GOVAPI_LS_PROD_SIGNER_FILE",
           "specimen": "GOVAPI_LS_SPECIMEN_SIGNER_FILE"}


def receipt_selection(reference):
    match = RECEIPT.fullmatch(reference)
    if not match or int(match[3]) > 2**63 - 1:
        raise ValueError("Select the receipt environment, file, assigned receipt ID and both original digests.")
    return match.groups()


def validate_selection(reference):
    if reference.startswith("file|"):
        from adapters.lesotho_lekuka_file import file_selection
        file_selection(reference)
    elif not VECTOR.fullmatch(reference):
        receipt_selection(reference)


def binding(reference):
    env, _, assigned, request_digest, _ = receipt_selection(reference)
    return sha256(f"ls|{env}|{assigned}|{request_digest}".encode()).hexdigest()


def decoded(value):
    if not isinstance(value, str) or not 1 <= len(value) <= 8192:
        raise ValueError
    data = base64.b64decode(value, validate=True)
    if not data or base64.b64encode(data).decode() != value:
        raise ValueError
    return data


def receipt_digest(device_signature, assigned, server_date):
    decoded(device_signature)
    if type(assigned) is not int or not 0 < assigned < 2**63 or not isinstance(server_date, str):
        raise ValueError
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}", server_date):
        raise ValueError
    datetime.fromisoformat(server_date)
    return sha256(f"{device_signature}{assigned}{server_date}".encode("ascii")).digest()


def verify_signer(path, signed, digest, server_date, environment):
    from cryptography import x509
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec, padding, rsa, utils

    thumbprint = signed["certificateThumbprint"]
    if not isinstance(thumbprint, str) or not re.fullmatch(r"[0-9a-fA-F]{40}", thumbprint):
        raise ValueError
    with Path(path).expanduser().open("rb") as stream:
        contents = stream.read(256 * 1024 + 1)
    if len(contents) > 256 * 1024:
        raise ValueError
    chain = json.loads(contents.decode("utf-8-sig"), object_pairs_hook=unique_fields)["certificate"]
    if not isinstance(chain, list) or not 1 <= len(chain) <= 8:
        raise ValueError
    certificates = [x509.load_pem_x509_certificate(pem.encode("ascii")) for pem in chain]
    matches = [cert for cert in certificates if cert.fingerprint(hashes.SHA1()).hex() == thumbprint.lower()]
    if len(matches) != 1:
        raise ValueError
    cert = matches[0]
    if environment != "specimen":
        from cryptography.x509.oid import NameOID

        names = [entry.value.casefold() for entry in cert.subject.get_attributes_for_oid(NameOID.COMMON_NAME)]
        authorities = [entry.value for entry in cert.subject.get_attributes_for_oid(NameOID.ORGANIZATION_NAME)]
        if (len(names) != 1 or authorities != ["Revenue Services Lesotho"] or "lekuka" not in names[0]
                or "sample" in names[0] or "specimen" in names[0]
                or ("test" in names[0]) != (environment == "test")):
            raise ValueError
    local = timezone(timedelta(hours=2))  # RSL's signed field is Lesotho local civil time.
    signed_at = datetime.fromisoformat(server_date).replace(tzinfo=local).astimezone(timezone.utc)
    if not cert.not_valid_before_utc <= signed_at <= cert.not_valid_after_utc:
        raise ValueError
    try:
        ca = cert.extensions.get_extension_for_class(x509.BasicConstraints).value.ca
        can_sign = cert.extensions.get_extension_for_class(x509.KeyUsage).value.digital_signature
    except x509.ExtensionNotFound:
        raise ValueError from None
    if ca or not can_sign:
        raise ValueError
    signer = cert.public_key()
    signature = decoded(signed["signature"])
    algorithm = utils.Prehashed(hashes.SHA256())
    try:
        if isinstance(signer, rsa.RSAPublicKey) and signer.key_size >= 2048:
            signer.verify(signature, digest, padding.PKCS1v15(), algorithm)
        elif isinstance(signer, ec.EllipticCurvePublicKey) and isinstance(signer.curve, ec.SECP256R1):
            signer.verify(signature, digest, ec.ECDSA(algorithm))
        else:
            raise ValueError
    except InvalidSignature:
        raise ValueError from None


class LekukaStatus:
    def status(self, reference):
        if reference.startswith("file|"):
            from adapters.lesotho_lekuka_file import read_file_status
            return read_file_status(reference)
        directory = os.getenv("GOVAPI_LS_RECEIPT_DIR")
        if not directory:
            raise SubmissionStatusError("Set GOVAPI_LS_RECEIPT_DIR for the retained receipt evidence.")
        directory = Path(directory).expanduser().resolve()
        if directory.is_relative_to(Path(__file__).resolve().parents[1]):
            raise SubmissionStatusError("Keep the Lekuka receipt evidence outside the Core checkout.")
        try:
            vector = VECTOR.fullmatch(reference)
            if vector:
                stem, digest = vector.groups()
                item = load_json(directory, stem + ".example.json", digest)
                expected = receipt_digest(item["receiptDeviceSignature"], item["receiptID"], item["serverDate"])
                if decoded(item["hash"]) != expected:
                    raise ValueError
                return {"state": EXAMPLE, "environment": "specimen", "environment_source": "operator-declared",
                        "source": "Revenue Services Lesotho · receipt hash calculation", "source_url": LS_URL,
                        "retrieval": "retained", "events": []}
            env, stem, assigned, request_digest, response_digest = receipt_selection(reference)
            signer = os.getenv(SIGNERS[env])
            if not signer:
                raise SubmissionStatusError(f"Set {SIGNERS[env]} to the independently obtained signing certificate response.")
            request = load_json(directory, stem + ".request.json", request_digest)["receipt"]
            response = load_json(directory, stem + ".response.json", response_digest)
            signature = response["receiptServerSignature"]
            if response["receiptID"] != int(assigned) or not isinstance(response["operationID"], str) or not response["operationID"]:
                raise ValueError
            device = request["receiptDeviceSignature"]
            if (not isinstance(request["invoiceNo"], str) or not request["invoiceNo"].strip()
                    or type(request["receiptGlobalNo"]) is not int or request["receiptGlobalNo"] < 1
                    or len(decoded(device["hash"])) != 32):
                raise ValueError
            server_date = response["serverDate"]
            digest = receipt_digest(device["signature"], response["receiptID"], server_date)
            if decoded(signature["hash"]) != digest:
                raise ValueError
            verify_signer(signer, signature, digest, server_date, env)
            return {"state": LS_SPECIMEN if env == "specimen" else LS_ACK, "source": LS_SOURCE, "source_url": LS_URL,
                    "environment": env, "environment_source": "operator-declared", "retrieval": "retained",
                    "server_signed_local": server_date, "events": []}
        except ImportError:
            raise SubmissionStatusError("Install cryptography to verify the retained receipt.") from None
        except (ValueError, KeyError, TypeError, OSError, AttributeError, RecursionError):
            raise SubmissionStatusError("The selected receipt evidence or signature could not be verified.") from None
