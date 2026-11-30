import base64
from io import BytesIO
import unittest
from unittest.mock import MagicMock, patch
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile

from adapters.peru_sunat import HOST, PATH, SOAP, SERVICE, UBL, SunatBeta


ISSUER = "9" * 11
SUMMARY = "RC-20990102-1"
TICKET = "synthetic-ticket"
REFERENCE = f"cdr:{SUMMARY}|{TICKET}"


def receipt(*, issuer=ISSUER, summary=SUMMARY, code="0", second_ref=None, day="2099-01-03"):
    return (f'<?xml version="1.0" encoding="ISO-8859-1"?><ApplicationResponse xmlns="{UBL}ApplicationResponse-2" '
            f'xmlns:a="{UBL}CommonAggregateComponents-2" xmlns:c="{UBL}CommonBasicComponents-2">'
            f'<c:ResponseDate>{day}</c:ResponseDate><c:Note>recepción</c:Note>'
            f'<a:ReceiverParty><a:PartyIdentification><c:ID>{issuer}</c:ID></a:PartyIdentification></a:ReceiverParty>'
            f'<a:DocumentResponse><a:Response><c:ReferenceID>{summary}</c:ReferenceID>'
            f'<c:ResponseCode>{code}</c:ResponseCode></a:Response><a:DocumentReference><c:ID>{second_ref or summary}</c:ID>'
            '</a:DocumentReference></a:DocumentResponse></ApplicationResponse>').encode("iso-8859-1")


def response(state, document=None, *, member=None, extra=False):
    content = ""
    if document is not None:
        data = BytesIO()
        with ZipFile(data, "w", ZIP_DEFLATED) as archive:
            archive.writestr(member or f"R-{ISSUER}-{SUMMARY}.xml", document)
            if extra:
                archive.writestr("other.xml", document)
        content = "<content>" + base64.b64encode(data.getvalue()).decode() + "</content>"
    return (f'<s:Envelope xmlns:s="{SOAP[1:-1]}"><s:Body><p:getStatusResponse xmlns:p="{SERVICE[1:-1]}">'
            f'<status>{content}<statusCode>{state}</statusCode></status></p:getStatusResponse></s:Body></s:Envelope>').encode()


class SunatReceiptTests(unittest.TestCase):
    def result(self, raw, reference=REFERENCE):
        client = SunatBeta(ISSUER + "TEST", "local-example")
        connection = MagicMock()
        reply = connection.getresponse.return_value.__enter__.return_value
        reply.status = 200
        reply.read.return_value = raw
        with patch("adapters.peru_sunat.HTTPSConnection", return_value=connection) as transport:
            result = client.status(reference)
        transport.assert_called_once_with(HOST, timeout=15)
        method, path, request, _ = connection.request.call_args.args
        self.assertEqual((method, path), ("POST", PATH))
        self.assertEqual(ET.fromstring(request).find(f"{SOAP}Body/{SERVICE}getStatus/ticket").text, TICKET)
        self.assertNotIn(ISSUER, str(result))
        self.assertNotIn(TICKET, str(result))
        return result

    def test_pending_success_error_and_original_ticket_only(self):
        self.assertEqual(self.result(response("98"))["cdr_state"], "Pending")
        for status, code, expected in (("0", "0", "Accepted"), ("99", "2047", "Rejected")):
            result = self.result(response(status, receipt(code=code)))
            self.assertEqual((result["cdr_state"], result["cdr_date"]), (expected, "2099-01-03"))
        self.assertEqual(self.result(response("0"), TICKET), {"state": "Processed successfully", "events": []})

    def test_processing_survives_mismatched_or_missing_receipt(self):
        for raw in (response("0"), response("0", receipt(), member="another.xml"), response("0", receipt(), extra=True),
                    response("0", receipt(issuer="8" * 11)), response("0", receipt(summary="RC-20990102-2")),
                    response("0", receipt(second_ref="RC-20990102-3")), response("0", receipt(day="2099-02-30")),
                    response("0", receipt().replace(b"<c:ResponseCode>", b"</a:Response><a:Response><c:ResponseCode>")),
                    response("0", b"<unrelated/>")):
            with self.subTest():
                result = self.result(raw)
                self.assertEqual((result["state"], result["cdr_state"]), ("Processed successfully", "Unconfirmed"))
                self.assertNotIn("cdr_date", result)
