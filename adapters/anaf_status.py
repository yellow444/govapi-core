"""Read processing status for an existing RO e-Factura TEST upload."""

from contextlib import closing
from http.client import HTTPException, HTTPSConnection
import re
from xml.etree import ElementTree

from adapters.submission_status import BODY_LIMIT, SubmissionStatusError, bearer_token


STATES = {
    "in prelucrare": "Processing",
    "ok": "Invoice validated and processed",
    "nok": "Invoice validation failed",
    "XML cu erori nepreluat de sistem": "XML rejected at upload",
}
STATUS_HEADER = "{mfp:anaf:dgti:efactura:stareMesajFactura:v1}header"


class AnafInvoiceTest:
    def __init__(self, token):
        self.token = bearer_token(token)

    def status(self, reference):
        if not re.fullmatch(r"[1-9][0-9]{0,19}", reference):
            raise ValueError("Use the upload index of a single TEST invoice.")
        path = f"/test/FCTEL/rest/stareMesaj?id_incarcare={reference}"
        try:
            with closing(HTTPSConnection("api.anaf.ro", timeout=12)) as connection:
                connection.request("GET", path, headers={"Authorization": "Bearer " + self.token,
                                                         "Accept": "application/xml"})
                with connection.getresponse() as response:
                    if response.status != 200:
                        raise SubmissionStatusError("ANAF could not return this invoice status.")
                    data = response.read(BODY_LIMIT + 1)
            if len(data) > BODY_LIMIT:
                raise SubmissionStatusError("The ANAF response exceeded the read limit.")
            xml = data.decode("utf-8-sig")
            if "<!DOCTYPE" in xml or "<!ENTITY" in xml or "\x00" in xml:
                raise SubmissionStatusError("Unexpected ANAF XML format.")
            root = ElementTree.fromstring(xml)
        except (OSError, HTTPException, UnicodeError, ElementTree.ParseError):
            raise SubmissionStatusError("Could not read ANAF status XML.") from None
        code = root.get("stare")
        if root.tag != STATUS_HEADER or len(root) or code not in STATES:
            raise SubmissionStatusError("ANAF did not return a recognized invoice status.")
        return {"state": STATES[code], "events": []}
