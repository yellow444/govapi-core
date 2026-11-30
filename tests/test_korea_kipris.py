from email.message import Message
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit
from xml.etree import ElementTree as ET

from adapters.korea_kipris import HOST, OPERATION, RECORDS, KiprisDocument
from adapters.submission_status import SubmissionStatusError


class KiprisTests(unittest.TestCase):
    def setUp(self):
        self.app = "10" + "1" * 11
        self.doc = "2" * 15
        root = ET.fromstring("<response><header><resultCode/><resultMsg/></header><body><items/></body></response>")
        self.items = root.find("./body/items")
        self.row = ET.SubElement(self.items, "relateddocsonfileInfo")
        title, english, status, english_status = next(iter(RECORDS))
        for k, v in {"applicationNumber": self.app, "documentNumber": self.doc, "documentDate": "20260102",
                     "documentTitle": title, "documentTitleEng": english, "status": status, "statusEng": english_status,
                     "step": "출원"}.items():
            ET.SubElement(self.row, k).text = v
        self.raw = lambda: ET.tostring(root, encoding="utf-8")

    def test_live_uses_only_fixed_https_and_encodes_raw_key(self):
        ref = f"live:{self.app}|{self.doc}"
        key = "fixture+A/B=="
        reader = KiprisDocument(key, "", {"my-doc": ref})
        with patch("adapters.korea_kipris.HTTPSConnection") as connection:
            reply = connection.return_value.getresponse.return_value.__enter__.return_value
            reply.status = 200
            reply.headers = Message()
            reply.headers["Content-Type"] = "text/xml; charset=utf-8"
            reply.read.return_value = self.raw()
            result = reader.status(ref)
            self.assertEqual((result["state"], result["document_date"], result["source"]),
                             ("Patent application accepted", "2026-01-02", "KIPRISPlus API"))
            self.assertNotIn(key, str(result))
            self.assertNotIn(self.doc, str(result))
            connection.assert_called_once_with(HOST, timeout=10)
            method, path = connection.return_value.request.call_args.args
            self.assertEqual(method, "GET")
            self.assertEqual(urlsplit(path).path, OPERATION)
            self.assertEqual(parse_qs(urlsplit(path).query), {"applicationNumber": [self.app], "accessKey": [key]})
            for raw in (b"<response><header><resultCode>30</resultCode></header></response>",
                        b"<!DOCTYPE response>" + self.raw(), self.raw().replace(self.doc.encode(), b"3" * 15),
                        self.raw().replace(self.app.encode(), b"4" * 13), self.raw().replace(b"20260102", b"20260431"),
                        self.raw().replace(b"Patent Application", b"Other document"), self.raw().replace(b"Accepted", b"Read")):
                reply.read.return_value = raw
                with self.assertRaises(SubmissionStatusError):
                    reader.status(ref)
            self.items.append(self.row)
            reply.read.return_value = self.raw()
            with self.assertRaises(SubmissionStatusError):
                reader.status(ref)
            reply.status = 302
            with self.assertRaises(SubmissionStatusError):
                reader.status(ref)

    def test_sources_are_explicit_and_saved_bytes_pinned(self):
        with tempfile.TemporaryDirectory() as temp, patch("adapters.korea_kipris.HTTPSConnection") as connection:
            raw = self.raw()
            digest = sha256(raw).hexdigest()
            path = Path(temp) / (digest + ".xml")
            path.write_bytes(raw)
            for mode, environment in (("saved", "prod"), ("example", "demo")):
                ref = f"{mode}:{self.app}|{self.doc}|{digest}"
                reader = KiprisDocument("", temp, {"my-doc": ref})
                self.assertEqual(reader.status(ref)["environment"], environment)
            path.write_bytes(raw + b" ")
            with self.assertRaises(SubmissionStatusError):
                reader.status(ref)
            connection.assert_not_called()
