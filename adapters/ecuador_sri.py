"""Read an existing electronic tax document's authorization in SRI certification."""

from contextlib import closing
from http.client import HTTPSConnection, HTTPException
import re
from xml.etree import ElementTree


HOST = "celcer.sri.gob.ec"
PATH = "/comprobantes-electronicos-ws/AutorizacionComprobantesOffline"
SOAP = "http://schemas.xmlsoap.org/soap/envelope/"
SERVICE = "http://ec.gob.sri.ws.autorizacion"
LIMIT = 4 * 1024 * 1024
STATES = {
    "AUTORIZADO": "Authorized", "AUT": "Authorized",
    "NO AUTORIZADO": "Not authorized", "RECHAZADO": "Not authorized", "NAT": "Not authorized",
    "EN PROCESAMIENTO": "Processing", "PPR": "Processing",
}


class SriStatusError(Exception):
    """SRI certification did not return a usable authorization result."""


class SriCertification:
    def status(self, reference):
        if not re.fullmatch(r"[0-9]{23}1[0-9]{25}", reference):
            raise ValueError("Use a certification access key for an operator-owned document.")
        weighted = sum(int(digit) * (2 + index % 6) for index, digit in enumerate(reversed(reference[:-1])))
        check = 11 - weighted % 11
        if int(reference[-1]) != {10: 1, 11: 0}.get(check, check):
            raise ValueError("The configured SRI access key has an invalid check digit.")
        body = (
            f'<soap:Envelope xmlns:soap="{SOAP}" xmlns:aut="{SERVICE}"><soap:Body>'
            f"<aut:autorizacionComprobante><claveAccesoComprobante>{reference}</claveAccesoComprobante>"
            "</aut:autorizacionComprobante></soap:Body></soap:Envelope>"
        )
        try:
            with closing(HTTPSConnection(HOST, timeout=15)) as connection:
                connection.request("POST", PATH, body=body, headers={"Content-Type": "text/xml; charset=utf-8",
                                                                   "SOAPAction": '""'})
                with connection.getresponse() as response:
                    if response.status != 200:
                        raise SriStatusError("SRI certification could not return an authorization result.")
                    raw = response.read(LIMIT + 1)
            return authorization_result(raw, reference)
        except (OSError, HTTPException, ValueError, ElementTree.ParseError):
            raise SriStatusError("SRI certification returned an unreadable response.") from None


def authorization_result(raw, reference):
    if len(raw) > LIMIT:
        raise SriStatusError("SRI certification response exceeded the size limit.")
    xml = raw.decode("utf-8-sig")
    if "<!DOCTYPE" in xml or "<!ENTITY" in xml or "\x00" in xml:
        raise SriStatusError("Unsupported SOAP response.")
    response = ElementTree.fromstring(xml).find(
        f"{{{SOAP}}}Body/{{{SERVICE}}}autorizacionComprobanteResponse/RespuestaAutorizacionComprobante"
    )
    if response is None or (response.findtext("claveAccesoConsultada") or "").strip() != reference:
        raise SriStatusError("SRI returned no matching response for this document.")
    entries = response.findall("autorizaciones/autorizacion")
    if (response.findtext("numeroComprobantes") or "").strip() != str(len(entries)):
        raise SriStatusError("SRI returned an inconsistent result count.")
    states = set()
    for entry in entries:
        state = STATES.get((entry.findtext("estado") or "").strip())
        if state is None or (entry.findtext("ambiente") or "PRUEBAS").strip() != "PRUEBAS":
            raise SriStatusError("Unrecognized SRI certification outcome.")
        states.add(state)
    if len(states) > 1:
        raise SriStatusError("SRI returned conflicting authorization outcomes.")
    return {"state": next(iter(states), "No authorization result"), "events": []}
