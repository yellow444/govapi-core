from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from adapters.greece_mydata import NS
from adapters.mydata_pilot import ALIAS, MATCHED, PENDING, PILOT, MyDataPilot, assigned
from adapters.submission_status import SubmissionStatusError
from serve import BellExport


UID = "1a" * 20
MARK = "8945125"
ACK = (f"<response><index>1</index><invoiceUid>{UID}</invoiceUid><invoiceMark>{MARK}</invoiceMark>"
       "<statusCode>Success</statusCode></response>")
REPLY = ("<ResponseDoc>" + ACK + "</ResponseDoc>").encode()


class MyDataPilotTests(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.pilot = self.load(self.directory.name)

    def load(self, directory, user="test-erp"):
        return MyDataPilot(user, "test-key", directory, "990000001", "990000002", "2099-11-25")

    def send(self, pilot=None):
        pilot = pilot or self.pilot
        with patch("adapters.mydata_pilot.exchange", return_value=(REPLY, "application/xml")) as send:
            self.assertIn("assigned", pilot.send_one()["state"])
        return ET.fromstring(send.call_args.args[-1])[0]

    def readback(self, invoice, uid=UID, mark=MARK):
        root = ET.Element(NS + "RequestedDoc")
        if invoice is not None:
            box = ET.SubElement(root, NS + "invoicesDoc")
            box.append(invoice)
            for tag, value in (("mark", mark), ("uid", uid)):
                field = ET.Element(NS + tag)
                field.text = value
                invoice.insert(0, field)
        return patch("adapters.greece_mydata.exchange", return_value=(ET.tostring(root), "application/xml"))

    def test_response_requires_one_successful_invoice_with_mark_and_uid(self):
        self.assertEqual(assigned(REPLY), (UID.upper(), MARK))
        for raw in (REPLY.replace(b"<index>1", b"<index>2"), REPLY.replace(b"invoiceMark", b"classificationMark"),
                    REPLY.replace(b"Success", b"ValidationError"), REPLY.replace(b"</ResponseDoc>", ACK.encode() + b"</ResponseDoc>"),
                    REPLY.replace(UID.encode(), b"-"), REPLY.replace(MARK.encode(), str(2**63).encode())):
            with self.subTest(), self.assertRaises(ValueError):
                assigned(raw)

    def test_reconciliation_survives_restart_and_concurrent_clicks(self):
        with patch("adapters.mydata_pilot.exchange", side_effect=SubmissionStatusError) as wire:
            with ThreadPoolExecutor(max_workers=4) as pool:
                outputs = list(pool.map(lambda _: self.pilot.send_one()["state"], range(4)))
            self.assertEqual(wire.call_count, 1)
            self.assertEqual(sum("unconfirmed" in item for item in outputs), 1)
            self.assertEqual(self.load(self.directory.name).status(PILOT)["state"], "Submission unconfirmed")
        with self.assertRaises(ValueError):
            self.load(self.directory.name, user="other-erp")

    def test_comparison_checks_uid_and_every_business_field(self):
        original = self.send()
        with self.readback(None):
            self.assertEqual(self.pilot.status(PILOT)["state"], PENDING)
        for uid, mark in (("0" * 40, MARK), (UID, str(int(MARK) + 1))):
            candidate = ET.fromstring(ET.tostring(original))
            with self.readback(candidate, uid=uid, mark=mark), self.assertRaises(SubmissionStatusError):
                self.pilot.status(PILOT)
        for tag in ("counterpart", "series", "issueDate", "vatAmount", "totalGrossValue", "classificationCategory"):
            changed = ET.fromstring(ET.tostring(original))
            elem = next(n for n in changed.iter() if n.tag.split("}")[-1] == tag)
            if len(elem):
                elem = elem[0]
            elem.text = "different"
            with self.subTest(field=tag), self.readback(changed), self.assertRaises(SubmissionStatusError):
                self.pilot.status(PILOT)
        with self.readback(original) as read:
            self.assertEqual(self.pilot.status(PILOT)["state"], MATCHED)
            self.assertEqual(read.call_args.args[4], f"/RequestTransmittedDocs?mark={int(MARK)-1}&maxMark={MARK}")
        with self.readback(None), self.assertRaises(SubmissionStatusError):
            self.pilot.status(PILOT)

    def test_bell_archive_requires_matching_journal_and_readback(self):
        invoice = self.send()
        feed = {"schema":1, "country":"gr", "environment":"test", "organization":"office",
                "case_binding":[ALIAS, self.pilot.reference_binding(PILOT)],
                "items":[{"id":f"receipt:{ALIAS}:invoice-matched", "subject":f"{ALIAS} · {MATCHED}",
                          "received_at":"2099-11-25T12:00:00+00:00"}]}
        path = Path(self.directory.name) / "feed.json"
        path.write_text(json.dumps(feed), encoding="utf-8")
        with self.assertRaises(ValueError):
            BellExport(path, mydata_pilot=self.pilot)
        with self.readback(invoice):
            self.pilot.status(PILOT)
        self.assertEqual(BellExport(path, mydata_pilot=self.load(self.directory.name)).read()["items"], feed["items"])
        with TemporaryDirectory() as other:
            other_pilot = self.load(other)
            other_invoice = self.send(other_pilot)
            with self.readback(other_invoice):
                other_pilot.status(PILOT)
            with self.assertRaises(ValueError):
                BellExport(path, mydata_pilot=other_pilot)
