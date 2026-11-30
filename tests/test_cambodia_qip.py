from email.message import EmailMessage
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from adapters.cambodia_qip import (
    CdcVerification, FRAME_TITLE, KHMER_ISSUER, KHMER_VALID, KH_ISSUED, SubmissionStatusError,
    binding, selector, verify_capture,
)


ORIGIN = "https://verify.gov.kh/verify/" + "a" * 32 + "?key=" + "b" * 64
COMPANY = ".............. (CAMBODIA) CO., LTD."
REGISTRATION = "CDC-12.........."


def snapshot(verdict=KHMER_VALID, issuer=KHMER_ISSUER, certificate="Qualified Investment Project (sample)",
             company=COMPANY, registration="CDC-12....-....", origin=ORIGIN, frame_id="certificate@frame",
             renderer_url="https://renderer.verify.gov.kh/", extra_row=""):
    mail = EmailMessage()
    mail.make_related()
    mail["Snapshot-Content-Location"] = origin
    main = EmailMessage()
    main.set_content(f'<h2>{verdict}</h2><p>ចេញដោយ</p><p>{issuer}</p>'
                     f'<iframe title="{FRAME_TITLE}" src="cid:{frame_id}"></iframe>', subtype="html")
    main["Content-Location"] = ORIGIN
    mail.attach(main)
    renderer = EmailMessage()
    rows = (("Certificate", certificate), ("Company", company), ("Reg Number", registration))
    renderer.set_content("<table>" + "".join(f"<tr><th>{k}</th><td>{v}</td></tr>" for k, v in rows)
                         + extra_row + "</table>", subtype="html")
    renderer["Content-Location"] = renderer_url
    renderer["Content-ID"] = "<certificate@frame>"
    mail.attach(renderer)
    return mail.as_bytes()


class CdcDocumentTests(TestCase):
    def test_synthetic_holder_pdf_and_saved_verdict(self):
        from pypdf import PdfWriter
        from pypdf.annotations import Link
        from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

        writer = PdfWriter()
        page = writer.add_blank_page(width=600, height=800)
        font = DictionaryObject({NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
                                 NameObject("/BaseFont"): NameObject("/Helvetica")})
        page[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})})
        lines = ("Council for the Development of Cambodia", "Investment Registration Certificate of Qualified Investment Project",
                 "- Name of the Company: Example Company", "- Registration Number: CDC-XYZ-000")
        stream = DecodedStreamObject()
        stream.set_data(("BT /F1 10 Tf 12 TL 10 750 Td " + " T* ".join(f"({line}) Tj" for line in lines) + " ET").encode())
        page[NameObject("/Contents")] = stream
        writer.add_annotation(0, Link(rect=(10, 10, 180, 30), url=ORIGIN))
        pdf = BytesIO()
        writer.write(pdf)
        with TemporaryDirectory() as folder:
            data = pdf.getvalue()
            doc_hash = sha256(data).hexdigest()
            root = Path(folder)
            (root / (doc_hash + ".pdf")).write_bytes(data)
            reader = CdcVerification(root)
            for name in ("Example Company", "Different Company"):
                capture = snapshot(certificate="Qualified Investment Project", company=name, registration="CDC-XYZ-000")
                web_hash = sha256(capture).hexdigest()
                (root / (web_hash + ".mhtml")).write_bytes(capture)
                reference = f"issued|{doc_hash}|1|{web_hash}"
                if name == "Example Company":
                    result = reader.status(reference)
                    self.assertEqual((result["state"], result["retrieval"], result["events"]), (KH_ISSUED, "operator-saved", []))
                else:
                    with self.assertRaises(SubmissionStatusError):
                        reader.status(reference)

    def test_matched_sample_and_exact_issued_form(self):
        verify_capture(snapshot(), "sample", ORIGIN, COMPANY, REGISTRATION)
        name, number = "Example Company", "CDC-XYZ-000"
        capture = snapshot(certificate="Qualified Investment Project", company=name, registration=number)
        verify_capture(capture, "issued", ORIGIN, name, number)
        for selected in (("sample", name, number), ("issued", name + " Ltd", number),
                         ("issued", name, number + "1")):
            with self.subTest(selected=selected), self.assertRaises(SubmissionStatusError):
                verify_capture(capture, selected[0], ORIGIN, selected[1], selected[2])

    def test_rejects_mixed_pages_authorities_and_sample_types(self):
        cases = ({"origin": ORIGIN + "2"}, {"renderer_url": "https://example.com/"},
                 {"renderer_url": "https://renderer.verify.gov.kh.example.com/"},
                 {"frame_id": "unrelated@frame"}, {"issuer": "Other council"}, {"verdict": "Invalid"},
                 {"certificate": "Qualified Investment Project"}, {"company": "Real Company"},
                 {"registration": "CDC-34........"}, {"extra_row": "<tr><th>Company</th><td>X</td></tr>"})
        for change in cases:
            with self.subTest(change=change), self.assertRaises(SubmissionStatusError):
                verify_capture(snapshot(**change), "sample", ORIGIN, COMPANY, REGISTRATION)
        with self.assertRaises(SubmissionStatusError):
            verify_capture(snapshot(), "issued", ORIGIN, COMPANY, REGISTRATION)

    def test_file_pair_is_digest_and_page_bound(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            data = b"operator-saved"
            digest = sha256(data).hexdigest()
            reader = CdcVerification(root)
            path = root / (digest + ".pdf")
            with self.assertRaises(SubmissionStatusError):
                reader.pinned_file(digest, ".pdf")
            path.write_bytes(data)
            self.assertEqual(reader.pinned_file(digest, ".pdf"), data)
            path.write_bytes(data + b"changed")
            with self.assertRaises(SubmissionStatusError):
                reader.pinned_file(digest, ".pdf")
            selected = f"sample|{digest}|5|{digest}"
            self.assertEqual(selector(selected)[2], "5")
            self.assertNotEqual(binding(selected), binding(selected.replace("|5|", "|9|")))
            with self.assertRaises(ValueError):
                selector(selected.replace("|5|", "|0|"))
