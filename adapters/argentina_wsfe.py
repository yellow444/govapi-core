"""Confirm authorization of a single WSFEv1 voucher in ARCA homologación."""

import re
from xml.etree import ElementTree

from adapters.filing_soap import exchange, parse_xml
from adapters.submission_status import SubmissionStatusError


HOST = "wswhomo.afip.gov.ar"
SERVICE = "http://ar.gov.afip.dif.FEV1/"
AR = "{" + SERVICE + "}"
SOAP = "{http://schemas.xmlsoap.org/soap/envelope/}"


def one(parent, tag):
    items = parent.findall(tag)
    if len(items) != 1:
        raise SubmissionStatusError("Expected one field in the WSFEv1 voucher response.")
    return items[0]


class ArgentinaVoucher:
    def __init__(self, cuit, token, sign):
        if not re.fullmatch(r"[0-9]{11}", cuit):
            raise ValueError("Configure the eleven-digit CUIT represented by the homologation ticket.")
        if not all(re.fullmatch(r"[A-Za-z0-9+/]{1,16384}={0,2}", value) for value in (token, sign)):
            raise ValueError("Configure the current homologation WSAA token and signature.")
        self.auth = {"Token": token, "Sign": sign, "Cuit": cuit}

    def status(self, reference):
        match = re.fullmatch(r"([1-9][0-9]{0,2}):([1-9][0-9]{0,4}):([1-9][0-9]{0,7})", reference)
        if not match:
            raise ValueError("Use voucher type, point of sale and voucher number without leading zeros.")
        kind, point, number = match.groups()
        envelope = ElementTree.Element(SOAP + "Envelope")
        body = ElementTree.SubElement(envelope, SOAP + "Body")
        request = ElementTree.SubElement(body, AR + "FECompConsultar")
        auth = ElementTree.SubElement(request, AR + "Auth")
        for field, value in self.auth.items():
            ElementTree.SubElement(auth, AR + field).text = value
        query = ElementTree.SubElement(request, AR + "FeCompConsReq")
        for field, value in (("CbteTipo", kind), ("CbteNro", number), ("PtoVta", point)):
            ElementTree.SubElement(query, AR + field).text = value
        headers = {"Content-Type": "text/xml; charset=utf-8", "Accept": "text/xml",
                   "SOAPAction": '"' + SERVICE + 'FECompConsultar"'}
        raw, _ = exchange(None, HOST, 443, "POST", "/wsfev1/service.asmx", headers,
                          ElementTree.tostring(envelope, encoding="utf-8", xml_declaration=True))
        root = parse_xml(raw)
        if root.tag != SOAP + "Envelope":
            raise SubmissionStatusError("Expected a WSFEv1 SOAP response.")
        body = one(root, SOAP + "Body")
        response = one(body, AR + "FECompConsultarResponse")
        if len(body) != 1:
            raise SubmissionStatusError("Ambiguous WSFEv1 response.")
        result = one(response, AR + "FECompConsultarResult")
        if result.find(AR + "Errors") is not None and len(one(result, AR + "Errors")):
            raise SubmissionStatusError("The provider could not confirm this voucher.")
        voucher = one(result, AR + "ResultGet")
        expected = {"CbteTipo": kind, "PtoVta": point, "CbteDesde": number, "CbteHasta": number}
        for field, value in expected.items():
            if one(voucher, AR + field).text != value:
                raise SubmissionStatusError("The response did not identify the selected single voucher.")
        mode = one(voucher, AR + "EmisionTipo").text
        if (one(voucher, AR + "Resultado").text != "A" or mode not in ("CAE", "CAEA")
                or not re.fullmatch(r"[0-9]{14}", one(voucher, AR + "CodAutorizacion").text or "")):
            raise SubmissionStatusError("The response did not confirm a recognized voucher authorization.")
        return {"state": "Voucher authorized (" + mode + ")", "events": []}
