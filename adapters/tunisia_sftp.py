"""Match two operator-retained El Fatoora SFTP files under one TEST account."""

import base64
from datetime import datetime
from hashlib import sha256
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from adapters.submission_status import SubmissionStatusError


KIND = "El Fatoora retained SFTP response"
STATE = "Matched invoice and TTN reference in retained SFTP response"
SOURCE = "TTN El Fatoora · operator-retained SFTP in/out files"
DS = "{http://www.w3.org/2000/09/xmldsig#}"
SELECTOR = re.compile(r"([A-Za-z0-9][A-Za-z0-9_-]{0,48})\|([0-9a-f]{64})\|([0-9a-f]{64})")
LIMIT = 2 * 1024 * 1024


def printed_date(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{6}", value):
        raise ValueError
    datetime.strptime(value, "%d%m%y")
    return value


def one(root, path):
    nodes = root.findall(path)
    if len(nodes) != 1:
        raise ValueError
    return nodes[0]


def value(node):
    if len(node) or not (node.text or "").strip():
        raise ValueError
    return node.text.strip()


def signature(root, name):
    sig = one(root, f"{DS}Signature[@Id='{name}']")
    one(sig, DS+"SignedInfo")
    encoded = value(one(sig, DS+"SignatureValue"))
    if not base64.b64decode("".join(encoded.split()), validate=True):
        raise ValueError
    return sig


def canonical_invoice(tree):
    for node in tree.iter():
        if len(node) and node.text and not node.text.strip():
            node.text = None
        if node.tail and not node.tail.strip():
            node.tail = None
    return ET.canonicalize(ET.tostring(tree, encoding="unicode"))


class RetainedInvoice:
    def __init__(self, directory, issuer):
        self.root = Path(directory).expanduser().resolve()
        if (not directory or not self.root.is_dir() or
                any((p / ".git").exists() for p in (self.root, *self.root.parents)) or
                not re.fullmatch(r"[A-Z0-9/]{6,24}", issuer)):
            raise ValueError("Choose a private TEST account directory and issuer fiscal identifier.")
        self.issuer = issuer

    def binding(self, reference):
        if not SELECTOR.fullmatch(reference):
            raise ValueError("Select the invoice filename stem and both original SHA-256 digests.")
        return sha256(f"tn|test|{self.issuer}|{reference}".encode()).hexdigest()

    def load(self, folder, invoice, digest):
        path = self.root / folder / (invoice + ".xml")
        if path.resolve() != path or not path.is_file():
            raise ValueError
        with path.open("rb") as handle:
            raw = handle.read(LIMIT + 1)
        if len(raw) > LIMIT or sha256(raw).hexdigest() != digest:
            raise ValueError
        # Parse the supported UTF-8 subset with no entity declarations or DTD.
        xml = raw.decode("utf-8-sig")
        if "\x00" in xml or "<!DOCTYPE" in xml.upper():
            raise ValueError
        root = ET.fromstring(xml)
        if root.tag != "TEIF" or root.get("version") != "1.8.7" or root.get("controlingAgency") not in ("TTN", "Tunisie TradeNet"):
            raise ValueError
        header, body = one(root, "InvoiceHeader"), one(root, "InvoiceBody")
        sender = one(header, "MessageSenderIdentifier")
        bgm = one(body, "Bgm")
        if (sender.get("type") != "I-01" or value(sender) != self.issuer or
                value(one(bgm, "DocumentIdentifier")) != invoice or one(bgm, "DocumentType").get("code") != "I-11"):
            raise ValueError
        for tag in ("Dtm", "PartnerSection", "LinSection", "InvoiceMoa"):
            one(body, tag)
        signature(root, "SigFrs")
        return root

    def status(self, reference):
        self.binding(reference)
        try:
            invoice, first, second = reference.split("|")
            sent = self.load("in", invoice, first)
            result = self.load("out", invoice, second)
            if sent.findall("RefTtnVal") or len(sent.findall(DS+"Signature")) != 1:
                raise ValueError
            ref = one(result, "RefTtnVal")
            number = one(ref, "Reference")
            if number.get("refID") != "I-88" or len(value(number)) > 70:
                raise ValueError
            stamp = one(one(ref, "ReferenceDate"), "DateText")
            if stamp.get("functionCode") != "I-37" or stamp.get("format") != "DDMMYY":
                raise ValueError
            when = printed_date(value(stamp))
            cev = value(one(ref, "ReferenceCev"))
            if not base64.b64decode("".join(cev.split()), validate=True):
                raise ValueError
            result.remove(ref)
            result.remove(signature(result, "SigTTN"))
            if result.findall(f"{DS}Signature[@Id='SigCEv']"):
                result.remove(signature(result, "SigCEv"))
            # Check the entire retained invoice and supplier signature, ignoring only
            # formatting whitespace around elements. No externally supplied XML is executed.
            if canonical_invoice(sent) != canonical_invoice(result):
                raise ValueError
        except (ValueError, ET.ParseError, OSError, UnicodeError, RecursionError):
            raise SubmissionStatusError("The retained TEST invoice and SFTP response did not match.") from None
        return {"state": STATE, "source": SOURCE, "environment": "test", "environment_source": "operator-declared",
                "reference_date_printed": when, "events": []}
