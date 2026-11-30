import json
import unittest
from unittest.mock import patch

from adapters.honduras_cdpc import (
    CASE, HONDURAS_ACK, ORDER, PDF_LIMIT, HondurasMerger, acknowledged, check_heading, check_index,
    check_original, normalized, parse_reference,
)
from adapters.submission_status import SubmissionStatusError


CASE_NUMBER = "9999-NC-1-2090"
LINK = "https://cdpc.hn/wp-content/uploads/2090/01/fictional-resolution.pdf"


def row(case=CASE_NUMBER, link=LINK):
    return (f'<div class="uagb-columns__inner-wrap"><div><a href="/icon.pdf"><img></a></div>'
            f'<div><h6><a href="{link}">Fictional operator</a></h6></div><div><h6>{case}</h6></div></div>')


def register(rows, title="Resolución Concentraciones Económicas 2090"):
    html = f"<details><summary>{title}</summary>{rows}</details>"
    return json.dumps({"id": 2282, "content": {"rendered": html}}).encode()


class HondurasTests(unittest.TestCase):
    def test_same_row_and_unique_link(self):
        check_index(register(row() + row(link=LINK.replace("fictional", "revised"))), CASE_NUMBER, LINK)
        other = "9998-NC-1-2090"
        wrong = LINK.replace("fictional", "unrelated")
        for document in (register(row() * 2), register(row(link=wrong) + row(case=other)),
                         register(row(), "General notices"), register(row().replace("</h6>", " extra</h6>", 2)),
                         b'{"id":1}', b'{}', b'[]', b'bad'):
            with self.subTest(document=document), self.assertRaises(SubmissionStatusError):
                check_index(document, CASE_NUMBER, LINK)

    def test_restrict_public_host_and_document_path(self):
        self.assertEqual(parse_reference(f"{CASE_NUMBER}|{LINK}"), (CASE_NUMBER, LINK))
        for bad in (LINK.replace("cdpc.hn", "example.org"), LINK.replace("https:", "http:"),
                    LINK.replace("2090/01", "../uploads"), LINK.replace("fictional", "%2Fprivate"),
                    LINK + "?other", LINK.replace(".pdf", ".jpg"), LINK.replace("cdpc.hn", "cdpc.hn:8443")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse_reference(f"{CASE_NUMBER}|{bad}")
        self.assertFalse(CASE.fullmatch("invalid"))

    def test_heading_and_operative_section(self):
        header = normalized("Comisión para la Defensa y Promoción de la Competencia. "
                            f"Expediente administrativo número {CASE_NUMBER}.")
        check_heading(header, CASE_NUMBER)
        for bad in (header.replace("COMISION", "OTHER"), header.replace(CASE_NUMBER, "9998-NC-1-2090"),
                    header + " EXPEDIENTE ADMINISTRATIVO NUMERO 9998-NC-1-2090"):
            with self.assertRaises(SubmissionStatusError):
                check_heading(bad, CASE_NUMBER)
        ending = f" POR TANTO LA COMISION {ORDER} MOTIVOS SEGUNDO OTRO PUNTO NOTIFIQUESE "
        self.assertTrue(acknowledged(ending))
        for bad in (ending.replace("POR TANTO", "ANTECEDENTES"), ending.replace("NOTIFIQUESE", ""),
                    ending.replace("TENER POR", "NO TENER POR"), ending + " RESUELVE OTRA SOLICITUD ",
                    ending.replace("PRIMERO", "SEGUNDO"), ending.replace("ECONOMICA", "ECONOMICA123")):
            self.assertFalse(acknowledged(bad))

    def test_page_limits_and_original_hash_cache(self):
        with patch("adapters.honduras_cdpc.run_local", return_value=b"Pages: 61\n"):
            for doc in (b"html", b"%PDF-" + b"x" * PDF_LIMIT, b"%PDF-fixture"):
                with self.assertRaises(SubmissionStatusError):
                    check_original(doc, CASE_NUMBER)
        case = HondurasMerger()
        ref = f"{CASE_NUMBER}|{LINK}"
        with patch("adapters.honduras_cdpc.download",
                   side_effect=[register(row()), b"%PDF-1", register(row()), b"%PDF-1",
                                register(row()), b"%PDF-2"]), patch("adapters.honduras_cdpc.check_original") as verify:
            self.assertEqual(case.status(ref)["state"], HONDURAS_ACK)
            first = case.status(ref)["document_digest"]
            self.assertNotEqual(case.status(ref)["document_digest"], first)
            self.assertEqual(verify.call_count, 2)
