import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adapters.nicaragua_gaceta import binding, publication, selector
from public_case_watch import NI_STATES, public_attribution
from serve import BellExport

REFERENCE = "2040-M9999"
HEAD = """<table id="consultaResultadosTable"><thead><tr>
<th>N° Registro</th><th>Fecha de Ingreso</th><th>Tipo Trámite</th><th>Entidad</th>
<th>N° Gaceta</th><th>Enlace</th><th>Fecha Publicación</th><th>Fe de Errata</th><th>Estado</th>
</tr></thead><tbody>"""
ROW = """<tr class="consulta-row"><td>2040-M9999</td><td>01/03/2040</td><td>Trámite A.1</td><td>Example</td>
<td>12</td><td><a href="/ediciones?search=04%2F03%2F2040">Abrir Gaceta</a></td>
<td>04/03/2040</td><td>-</td><td>Publicado</td></tr>"""
EDITION = """<h3><a href="/la-gaceta-no-12-example/">La Gaceta - No. 12 Example</a></h3>
<p class="author">04/03/2040</p>"""


def read_edition(path):
    return EDITION


class PublicationTests(unittest.TestCase):
    def test_exact_row_and_correction(self):
        other = ROW.replace(REFERENCE, REFERENCE + "1")
        value, observation = publication(HEAD + other + ROW, REFERENCE, read_edition)
        self.assertTrue(value.startswith("Publicado.12.2040-03-04.-.2040-03-01."))
        self.assertEqual(observation["procedure_type"], "Trámite A.1")
        self.assertFalse(observation["issue_mismatch"])
        self.assertFalse(observation["date_mismatch"])
        self.assertEqual(observation["issue"], "12")
        corrected = ROW.replace(">-<", ">N° Gaceta: 15 Fecha: 07/03/2040<")
        self.assertEqual(publication(HEAD + corrected, REFERENCE, read_edition)[1]["errata"], "15/2040-03-07")

    def test_edition_comparison(self):
        for page, expected in ((EDITION.replace("12", "13"), (True, False)),
                               (EDITION.replace("04/03", "05/03"), (False, True))):
            result = publication(HEAD + ROW, REFERENCE, lambda path: page)[1]
            self.assertEqual((result["issue_mismatch"], result["date_mismatch"]), expected)
        for page in ("", EDITION * 2, EDITION.replace("No. 12", "No. 13")):
            with self.assertRaises(ValueError):
                publication(HEAD + ROW, REFERENCE, lambda path: page)
        with self.assertRaises(ValueError):
            publication(HEAD + ROW.replace("/ediciones", "https://example.org/ediciones"), REFERENCE, read_edition)

    def test_fail_closed(self):
        for html in (HEAD, HEAD + ROW * 2, HEAD.replace("Estado", "Other") + ROW,
                     HEAD + ROW.replace("04/03", "31/02"), HEAD + ROW.replace("Publicado", "Unknown")):
            with self.assertRaises(ValueError):
                publication(html, REFERENCE, read_edition)
        with self.assertRaises(ValueError):
            selector(REFERENCE + "&search=other")

    def test_archive_binding_and_sequence(self):
        provider = (None, None, None, {"notice": REFERENCE})
        item = {"id": "la-gaceta:notice:1.Publicado.12.2040-03-04.-",
                "subject": f"notice · {NI_STATES['Publicado']}", "received_at": "2040-03-05T00:00:00+00:00"}
        feed = {"schema": 1, "country": "ni", "environment": "prod", "organization": "office",
                "case_binding": ["notice", binding(REFERENCE)], "items": [item], **public_attribution("ni", "prod")}
        with TemporaryDirectory() as directory:
            path = Path(directory) / "feed.json"
            path.write_text(json.dumps(feed), encoding="utf8")
            self.assertEqual(BellExport(path, ni_provider=provider).read()["items"], [item])
            with self.assertRaises(ValueError):
                BellExport(path, ni_provider=(None, None, None, {"notice": "2040-M9998"}))
            feed["items"].append(item)
            path.write_text(json.dumps(feed), encoding="utf8")
            with self.assertRaises(ValueError):
                BellExport(path, ni_provider=provider)
