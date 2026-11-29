"""Bounded HTTPS reads with an operator's local DEMO or beta client certificate."""

from contextlib import closing
from http.client import HTTPException, HTTPSConnection
from pathlib import Path
import ssl
from xml.etree import ElementTree

from adapters.submission_status import SubmissionStatusError


LIMIT = 2 * 1024 * 1024


def client_context(cert, key, password=None):
    checkout = Path(__file__).resolve().parents[1]
    for value in (cert, key):
        path = Path(value)
        if not path.is_absolute() or path.resolve().is_relative_to(checkout) or not path.is_file():
            raise ValueError("Keep the test client certificate and key in absolute paths outside Core.")
    try:
        context = ssl.create_default_context()
        context.load_cert_chain(cert, key, password=lambda: password or "")
    except (OSError, ValueError):
        raise ValueError("Could not load the test certificate and private key.") from None
    return context


def exchange(context, host, port, method, path, headers, body=None):
    try:
        with closing(HTTPSConnection(host, port, context=context, timeout=12)) as connection:
            connection.request(method, path, headers=headers, body=body)
            with connection.getresponse() as response:
                if response.status != 200:
                    raise SubmissionStatusError("The test service could not complete the read.")
                raw = response.read(LIMIT + 1)
                content_type = response.getheader("Content-Type", "")
    except (OSError, HTTPException):
        raise SubmissionStatusError("Could not reach the test service with this certificate.") from None
    if len(raw) > LIMIT:
        raise SubmissionStatusError("The service response exceeded the read limit.")
    return raw, content_type


def parse_xml(data):
    try:
        xml = data.decode("utf-8-sig") if isinstance(data, bytes) else data
        if not xml or "<!DOCTYPE" in xml or "<!ENTITY" in xml or "\x00" in xml:
            raise ValueError
        return ElementTree.fromstring(xml)
    except (ValueError, ElementTree.ParseError):
        raise SubmissionStatusError("Expected a valid XML response.") from None
