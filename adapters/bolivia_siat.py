"""Read SIN's PILOTO validation result for one previously received mass invoice batch."""

from hashlib import sha256
import re
from xml.etree import ElementTree as ET

from adapters.filing_soap import exchange
from adapters.southern_cone import SOAP11, single, soap_result
from adapters.submission_status import SubmissionStatusError, bearer_token


SERVICE = "{https://siat.impuestos.gob.bo/}"
HOST = "pilotosiatservicios.impuestos.gob.bo"
PATH = "/v2/ServicioFacturacionCompraVenta"
OPERATION = "validacionRecepcionMasivaFactura"
STATES = {"901": "Batch validation pending", "904": "Batch validation has observations",
          "908": "Batch validated"}


def local_value(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9+/=._:-]{1,512}", value):
        raise ValueError("Use the original local SIAT value.")
    return value


class MassBatch:
    def __init__(self, token, system, nit, branch, point, mode, cuis, cufd):
        if (not re.fullmatch(r"[1-9][0-9]{0,17}", nit) or mode not in ("1", "2")
                or not all(re.fullmatch(r"0|[1-9][0-9]{0,8}", val) for val in (branch, point))):
            raise ValueError("Select the authorized issuer, branch, point of sale and online modality.")
        self.token = bearer_token(token)
        self.context = {"codigoAmbiente": "2", "codigoDocumentoSector": "1", "codigoEmision": "3",
                        "codigoModalidad": mode, "codigoPuntoVenta": point, "codigoSistema": local_value(system),
                        "codigoSucursal": branch, "cufd": local_value(cufd), "cuis": local_value(cuis),
                        "nit": nit, "tipoFacturaDocumento": "1"}

    def binding(self, reference):
        scope = [self.context[key] for key in ("codigoSistema", "nit", "codigoSucursal", "codigoPuntoVenta", "codigoModalidad")]
        return sha256("|".join(["bo", "piloto", *scope, local_value(reference)]).encode()).hexdigest()

    def status(self, reference):
        receipt = local_value(reference)
        envelope = ET.Element(SOAP11 + "Envelope")
        body = ET.SubElement(envelope, SOAP11 + "Body")
        operation = ET.SubElement(body, SERVICE + OPERATION)
        request = ET.SubElement(operation, "SolicitudServicioValidacionRecepcionMasiva")
        for key, value in {**self.context, "codigoRecepcion": receipt}.items():
            ET.SubElement(request, key).text = value
        headers = {"apikey": "TokenApi " + self.token, "Content-Type": "text/xml; charset=utf-8", "SOAPAction": '""'}
        raw, _ = exchange(None, HOST, 443, "POST", PATH, headers, ET.tostring(envelope, encoding="utf-8"))
        payload = soap_result(raw, SOAP11, SERVICE + OPERATION + "Response")
        result = single(payload, "RespuestaServicioFacturacion")
        code = single(result, "codigoEstado").text
        success = single(result, "transaccion").text
        if (single(result, "codigoRecepcion").text != receipt or code not in STATES
                or success not in ("true", "false", "1", "0") or code == "908" and success not in ("true", "1")):
            raise SubmissionStatusError("SIAT did not confirm a supported result for the selected receipt.")
        return {"state": STATES[code], "events": [], "environment": "test"}
