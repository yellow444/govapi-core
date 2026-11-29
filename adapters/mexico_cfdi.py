"""Read the SAT status of a CFDI 3.3/4.0 using the holder's original QR expression."""
import re
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET

from adapters.filing_soap import exchange, parse_xml
from adapters.submission_status import SubmissionStatusError

SOAP = "http://schemas.xmlsoap.org/soap/envelope/"
SERVICE = "http://tempuri.org/"
CONTRACT = "http://schemas.datacontract.org/2004/07/Sat.Cfdi.Negocio.ConsultaCfdi.Servicio"
SAT = "consultaqr.facturaelectronica.sat.gob.mx"
SERVICE_URL = f"https://{SAT}/ConsultaCFDIService.svc"
VERIFIER = "https://verificacfdi.facturaelectronica.sat.gob.mx/default.aspx"
RFC = r"[A-ZÑ&]{3,4}[0-9]{6}[0-9A-Z]{3}"


def normalize_qr_expression(reference):
    """Accept the complete CFDI 3.3/4.0 QR URL or its query-only form."""
    if not isinstance(reference, str) or not reference.strip():
        raise ValueError("Use the original SAT QR expression for CFDI 3.3 or 4.0.")
    candidate = reference.strip()
    if candidate.startswith("?"):
        candidate = VERIFIER + candidate
    elif "://" not in candidate:
        candidate = VERIFIER + "?" + candidate.lstrip("?")
    url = urlsplit(candidate)
    if (url.scheme != "https" or url.netloc.lower() != "verificacfdi.facturaelectronica.sat.gob.mx"
            or url.path.lower() != "/default.aspx" or url.fragment or len(candidate) > 512
            or any(ch.isspace() or ord(ch) < 32 for ch in candidate)):
        raise ValueError("Use the original SAT QR expression for CFDI 3.3 or 4.0.")
    return candidate


class CfdiStatus:
    def status(self, reference):
        reference = normalize_qr_expression(reference)
        url = urlsplit(reference)
        parts = [entry.partition("=") for entry in url.query.split("&")]
        values = {key: unquote(value) for key, sep, value in parts if sep}
        formats = {"id": r"[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}",
                   "re": RFC, "rr": RFC, "tt": r"[0-9]{1,18}(?:\.[0-9]{1,6})?", "fe": r"[a-zA-Z0-9+/=]{8}"}
        if (len(parts) != len(formats) or values.keys() != formats.keys()
                or any(not re.fullmatch(pattern, values[key]) for key, pattern in formats.items())):
            raise ValueError("Incomplete or unsupported CFDI expression.")
        envelope = ET.Element(f"{{{SOAP}}}Envelope")
        operation = ET.SubElement(ET.SubElement(envelope, f"{{{SOAP}}}Body"), f"{{{SERVICE}}}Consulta")
        ET.SubElement(operation, f"{{{SERVICE}}}expresionImpresa").text = reference
        service = urlsplit(SERVICE_URL)
        raw, _ = exchange(None, service.hostname, service.port or 443, "POST", service.path,
                          {"Content-Type": "text/xml; charset=utf-8",
                           "SOAPAction": '"http://tempuri.org/IConsultaCFDIService/Consulta"'},
                          ET.tostring(envelope, encoding="utf-8"))
        root = parse_xml(raw)
        results = root.findall(f"./{{{SOAP}}}Body/{{{SERVICE}}}ConsultaResponse/{{{SERVICE}}}ConsultaResult")
        if root.tag != f"{{{SOAP}}}Envelope" or len(results) != 1:
            raise SubmissionStatusError("Missing the SAT consultation result.")
        codes = results[0].findall(f"{{{CONTRACT}}}CodigoEstatus")
        states = results[0].findall(f"{{{CONTRACT}}}Estado")
        if len(codes) != 1 or not codes[0].text or len(states) != 1 or not states[0].text:
            raise SubmissionStatusError("Unexpected SAT status response.")
        code = codes[0].text.strip()
        state = states[0].text.strip()
        if code.startswith("N - 602") and state == "No Encontrado":
            return {"state": "Not found", "events": []}
        if code.startswith("S - ") and state in ("Vigente", "Cancelado"):
            return {"state": {"Vigente": "Valid", "Cancelado": "Cancelled"}[state], "events": []}
        raise SubmissionStatusError("SAT could not verify this expression.")
