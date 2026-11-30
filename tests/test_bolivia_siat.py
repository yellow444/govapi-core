from unittest import TestCase
from unittest.mock import patch
from xml.etree import ElementTree as ET

from adapters.bolivia_siat import HOST, OPERATION, PATH, SERVICE, SOAP11, STATES, MassBatch
from adapters.submission_status import SubmissionStatusError


def answer(code="908", receipt="invented-receipt", success="true"):
    envelope = ET.Element(SOAP11 + "Envelope")
    body = ET.SubElement(envelope, SOAP11 + "Body")
    result = ET.SubElement(ET.SubElement(body, SERVICE + OPERATION + "Response"), "RespuestaServicioFacturacion")
    for key, value in (("codigoEstado", code), ("codigoRecepcion", receipt), ("transaccion", success)):
        ET.SubElement(result, key).text = value
    return ET.tostring(envelope)


class BoliviaPilotoTest(TestCase):
    def setUp(self):
        self.batch = MassBatch("fixture", "fixture-system", "101", "0", "0", "2", "fixture-cuis", "fixture-cufd")

    def test_operation_environment_order_and_correlated_outcomes(self):
        for code, label in STATES.items():
            with self.subTest(code=code), patch("adapters.bolivia_siat.exchange", return_value=(answer(code), "text/xml")) as post:
                self.assertEqual(self.batch.status("invented-receipt"), {"state": label, "environment": "test", "events": []})
                _, host, port, method, path, headers, body = post.call_args.args
                self.assertEqual((host, port, method, path), (HOST, 443, "POST", PATH))
                self.assertEqual(headers["apikey"], "TokenApi fixture")
                operation = ET.fromstring(body).find(SOAP11 + "Body")[0]
                self.assertEqual(operation.tag, SERVICE + OPERATION)
                record, = operation
                self.assertEqual(record.tag, "SolicitudServicioValidacionRecepcionMasiva")
                self.assertEqual([e.tag for e in record], ["codigoAmbiente", "codigoDocumentoSector", "codigoEmision",
                    "codigoModalidad", "codigoPuntoVenta", "codigoSistema", "codigoSucursal", "cufd", "cuis", "nit",
                    "tipoFacturaDocumento", "codigoRecepcion"])
                self.assertEqual([record.findtext(k) for k in ("codigoAmbiente", "codigoEmision", "codigoRecepcion")],
                                 ["2", "3", "invented-receipt"])

    def test_rejects_other_batch_unconfirmed_success_or_ambiguous_response(self):
        duplicate = answer().replace(b"</codigoEstado>", b"</codigoEstado><codigoEstado>901</codigoEstado>")
        for response in (answer(receipt="wrong"), answer(code="999"), answer(success="false"), duplicate,
                         answer().replace(OPERATION.encode(), b"recepcionMasivaFactura")):
            with self.subTest(), patch("adapters.bolivia_siat.exchange", return_value=(response, "text/xml")):
                with self.assertRaises(SubmissionStatusError):
                    self.batch.status("invented-receipt")

    def test_archive_binding_survives_daily_code_rotation_and_distinguishes_scope(self):
        other = MassBatch("changed", "fixture-system", "101", "0", "0", "2", "new-cuis", "new-cufd")
        self.assertEqual(other.binding("batch"), self.batch.binding("batch"))
        self.assertNotEqual(other.binding("another"), self.batch.binding("batch"))
        other.context["codigoSucursal"] = "1"
        self.assertNotEqual(other.binding("batch"), self.batch.binding("batch"))
