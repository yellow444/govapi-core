import json
import base64
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import xml.etree.ElementTree as ET

from serve import BellExport
from adapters.submission_status import SubmissionStatusError
from adapters.tunisia_sftp import DS, RetainedInvoice, SOURCE, STATE


def fixture(directory, number="EXAMPLE-01", issuer="0000000EXAMPLE"):
    """Small synthetic XML fragments for the file matcher, without live certificates."""
    root = Path(directory)
    original = ET.fromstring(f"""<TEIF version="1.8.7" controlingAgency="TTN">
      <InvoiceHeader><MessageSenderIdentifier type="I-01">{issuer}</MessageSenderIdentifier></InvoiceHeader>
      <InvoiceBody><Bgm><DocumentIdentifier>{number}</DocumentIdentifier><DocumentType code="I-11">Invoice</DocumentType></Bgm>
      <Dtm><DateText functionCode="I-31" format="DDMMYY">010426</DateText></Dtm>
      <PartnerSection><PartnerDetails>Fictitious buyer</PartnerDetails></PartnerSection>
      <LinSection><Lin>Sample service</Lin></LinSection><InvoiceMoa><Moa>10.00</Moa></InvoiceMoa></InvoiceBody></TEIF>""")

    def add_signature(node, name):
        signature = ET.SubElement(node, DS+"Signature", Id=name)
        ET.SubElement(signature, DS+"SignedInfo")
        ET.SubElement(signature, DS+"SignatureValue").text = base64.b64encode(b"synthetic "+name.encode()).decode()

    add_signature(original, "SigFrs")
    reply = ET.fromstring(ET.tostring(original))
    reference = ET.fromstring('<RefTtnVal><Reference refID="I-88">EXAMPLE-REFERENCE</Reference><ReferenceDate>'
        '<DateText format="DDMMYY" functionCode="I-37">020426</DateText></ReferenceDate>'
        '<ReferenceCev>VEVTVA==</ReferenceCev></RefTtnVal>')
    reply.insert(2, reference)
    add_signature(reply, "SigTTN")
    for folder, tree in (("in", original), ("out", reply)):
        (root/folder).mkdir(exist_ok=True)
        (root/folder/(number+".xml")).write_bytes(ET.tostring(tree))
    return selector(root, number)


def selector(root, number):
    return "|".join([number, *(sha256((root/d/(number+".xml")).read_bytes()).hexdigest() for d in ("in", "out"))])


class TunisiaSftpTests(unittest.TestCase):
    def test_same_invoice_contents_and_generated_reference_only(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            selection = fixture(root)
            client = RetainedInvoice(str(root), "0000000EXAMPLE")
            result = client.status(selection)
            self.assertEqual(result, {"state": STATE, "source": SOURCE, "environment": "test",
                "environment_source": "operator-declared", "reference_date_printed": "020426", "events": []})
            self.assertNotEqual(client.binding(selection), client.binding(fixture(root,"EXAMPLE-02")))
            with self.assertRaises(SubmissionStatusError):
                RetainedInvoice(str(root), "9999999EXAMPLE").status(selection)
            out = root/"out/EXAMPLE-01.xml"
            saved = out.read_bytes()
            for old, new in ((b"10.00", b"11.00"), (b"EXAMPLE-01", b"EXAMPLE-03"), (b"I-88", b"I-89"),
                             (b"SigTTN", b"SigCEv"), (b"SigFrs", b"Other"), (b"020426", b"310226"),
                             (b"I-37", b"I-31"), (b"<RefTtnVal>", b"<RefTtnVal/><RefTtnVal>"),
                             (b'version="1.8.7"', b'version="1.8.8"')):
                self.assertIn(old,saved)
                out.write_bytes(saved.replace(old,new))
                with self.subTest(old=old), self.assertRaises(SubmissionStatusError):
                    client.status(selector(root,"EXAMPLE-01"))
            out.write_bytes(saved+b" ")
            with self.assertRaises(SubmissionStatusError):
                client.status(selection)
            out.rename(out.with_suffix(".error"))
            with self.assertRaises(SubmissionStatusError):
                client.status(selection)

    def test_export_keeps_printed_date_and_observation_time_distinct(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            reference = fixture(root)
            client = RetainedInvoice(str(root), "0000000EXAMPLE")
            alias = "my-invoice"
            provider = (client, SubmissionStatusError, "El Fatoora retained SFTP response", {alias: reference})
            observed = "2099-03-04T07:08:09+00:00"
            item = {"id": f"teif:{alias}:020426", "subject": f"{alias} · {STATE} · 020426", "received_at": observed}
            feed = {"schema": 1,"country":"tn","environment":"test","organization":"office",
                    "environment_source":"operator-declared","case_binding":[alias,client.binding(reference)],"items":[item]}
            path=root/"feed.json"
            path.write_text(json.dumps(feed))
            self.assertEqual(BellExport(path,tn_provider=provider).read()["items"][0]["received_at"], observed)
            item["id"]=f"teif:{alias}:030426"
            item["subject"]=f"{alias} · {STATE} · 030426"
            path.write_text(json.dumps(feed))
            with self.assertRaises(ValueError):
                BellExport(path,tn_provider=provider).read()
