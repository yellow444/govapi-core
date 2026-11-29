"""Read Chilean DTE upload status or a Paraguayan SIFEN document in its original batch."""

from contextlib import closing
from pathlib import Path
import re
import sqlite3
from xml.etree import ElementTree as ET

from adapters.filing_soap import client_context, exchange, parse_xml
from adapters.submission_status import SubmissionStatusError


SOAP11 = "{http://schemas.xmlsoap.org/soap/envelope/}"
SOAP12 = "{http://www.w3.org/2003/05/soap-envelope}"
AXIS = "{http://DefaultNamespace}"
SII = "{http://www.sii.cl/XMLSchema}"
SIFEN = "{http://ekuatia.set.gov.py/sifen/xsd}"
CHILE_STATES = {
    "RSC": "Rejected on schema validation", "SOK": "Schema validated", "CRT": "Cover sheet validated",
    "RFR": "Rejected on signature validation", "RCT": "Rejected on cover sheet validation", "EPR": "Upload processed",
}
PARAGUAY_STATES = {"Aprobado": "Document approved", "Aprobado con observación": "Document approved with observations",
                   "Rechazado": "Document rejected"}


def single(parent, tag):
    elements = parent.findall(tag)
    if len(elements) != 1:
        raise SubmissionStatusError("The fiscal service returned an ambiguous result.")
    return elements[0]


def soap_result(raw, soap, name):
    envelope = parse_xml(raw)
    if envelope.tag != soap + "Envelope":
        raise SubmissionStatusError("Expected the provider SOAP envelope.")
    body = single(envelope, soap + "Body")
    if len(body) != 1 or body[0].tag != name:
        raise SubmissionStatusError("Expected a single operation response.")
    return body[0]


class ChileanUpload:
    def __init__(self, rut, token):
        match = re.fullmatch(r"([0-9]{1,8})-([0-9Kk])", rut)
        if not match:
            raise ValueError("Use the taxpayer RUT and check digit, without grouping separators.")
        self.rut, self.dv = match[1], match[2].upper()
        self.token = token

    def status(self, reference):
        if not re.fullmatch(r"[0-9]{1,20}", reference):
            raise ValueError("Use the certification upload TrackId.")
        envelope = ET.Element(SOAP11 + "Envelope", {"xmlns:xsd": "http://www.w3.org/2001/XMLSchema"})
        body = ET.SubElement(envelope, SOAP11 + "Body")
        call = ET.SubElement(body, AXIS + "getEstUp", {SOAP11 + "encodingStyle": "http://schemas.xmlsoap.org/soap/encoding/"})
        for name, value in (("RutCompania", self.rut), ("DvCompania", self.dv), ("TrackId", reference), ("Token", self.token)):
            arg = ET.SubElement(call, name, {"{http://www.w3.org/2001/XMLSchema-instance}type": "xsd:string"})
            arg.text = value
        raw, _ = exchange(None, "maullin.sii.cl", 443, "POST", "/DTEWS/QueryEstUp.jws",
                          {"Content-Type": "text/xml; charset=utf-8", "SOAPAction": '""'}, ET.tostring(envelope, encoding="utf-8"))
        response = soap_result(raw, SOAP11, AXIS + "getEstUpResponse")
        result = parse_xml(single(response, "getEstUpReturn").text)
        if result.tag != SII + "RESPUESTA":
            raise SubmissionStatusError("Expected the SII upload response.")
        header = single(result, SII + "RESP_HDR")
        code = single(header, "ESTADO").text
        tracks = header.findall("TRACKID")
        if code not in CHILE_STATES or (tracks or code == "EPR") and [x.text for x in tracks] != [reference]:
            raise SubmissionStatusError("Unknown or mismatched SII upload result.")
        return {"state": CHILE_STATES[code], "events": []}


class ParaguayBatch:
    def __init__(self, cert, key, password, sequence_db, first, last):
        self.context = client_context(cert, key, password)
        self.db = Path(sequence_db)
        if not self.db.is_absolute() or self.db.resolve().is_relative_to(Path(__file__).resolve().parents[1]):
            raise ValueError("Use an absolute external path for the TEST message sequence.")
        if not re.fullmatch(r"[1-9][0-9]{0,14}", first) or not re.fullmatch(r"[1-9][0-9]{0,14}", last):
            raise ValueError("Reserve a numeric message control range for this taxpayer.")
        self.first, self.last = int(first), int(last)
        if self.first > self.last:
            raise ValueError("Invalid message control range.")

    def next_id(self):
        try:
            with closing(sqlite3.connect(self.db, isolation_level=None)) as connection:
                connection.execute("BEGIN IMMEDIATE")
                connection.execute("CREATE TABLE IF NOT EXISTS message_sequence (id INTEGER PRIMARY KEY CHECK(id=1), next INTEGER NOT NULL)")
                connection.execute("INSERT OR IGNORE INTO message_sequence VALUES (1, ?)", (self.first,))
                current, = connection.execute("SELECT next FROM message_sequence WHERE id=1").fetchone()
                if not self.first <= current <= self.last:
                    raise SubmissionStatusError("The allocated message control range is unavailable.")
                connection.execute("UPDATE message_sequence SET next=? WHERE id=1", (current + 1,))
                connection.commit()
                return str(current)
        except sqlite3.Error:
            raise SubmissionStatusError("Could not reserve a local message control number.") from None

    def status(self, reference):
        match = re.fullmatch(r"([0-9]{1,15})[|]([0-9]{44})", reference)
        if not match:
            raise ValueError("Supply the original SIFEN batch protocol and document control code.")
        envelope = ET.Element(SOAP12 + "Envelope")
        query = ET.SubElement(ET.SubElement(envelope, SOAP12 + "Body"), SIFEN + "rEnviConsLoteDe")
        ET.SubElement(query, SIFEN + "dId").text = self.next_id()
        ET.SubElement(query, SIFEN + "dProtConsLote").text = match[1]
        data, _ = exchange(self.context, "sifen-test.set.gov.py", 443, "POST", "/de/ws/consultas/consulta-lote.wsdl",
                           {"Content-Type": "application/soap+xml; charset=utf-8"}, ET.tostring(envelope, encoding="utf-8"))
        result = soap_result(data, SOAP12, SIFEN + "rResEnviConsLoteDe")
        code = single(result, SIFEN + "dCodResLot").text
        if code == "0361":
            return {"state": "Batch still processing", "events": []}
        if code != "0362":
            raise SubmissionStatusError("The batch result is unavailable.")
        rows = [r for r in result.findall(SIFEN + "gResProcLote") if single(r, SIFEN + "id").text == match[2]]
        if len(rows) != 1 or single(rows[0], SIFEN + "dEstRes").text not in PARAGUAY_STATES:
            raise SubmissionStatusError("The batch contains no unique outcome for this document.")
        return {"state": PARAGUAY_STATES[rows[0].findtext(SIFEN + "dEstRes")], "events": []}
