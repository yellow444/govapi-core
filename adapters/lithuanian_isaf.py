"""Read a DEMO i.SAF register file's processing state using VMI's authenticated WSDL."""

from datetime import datetime, timezone
import re
from threading import Lock
from urllib.parse import urlsplit

from adapters.filing_soap import client_context, exchange
from adapters.submission_status import SubmissionStatusError


HOST = "imas-demo.vmi.lt"
PORT = 8443
PATH = "/isaf-uploader/services/uploader"
ENDPOINT = f"https://{HOST}:{PORT}{PATH}"
STATES = {
    "UPLOADED": "File uploaded", "PROCESSING": "File processing",
    "ACCEPTED": "File accepted", "REJECTED": "File rejected", "UPLOAD_REJECTED": "Upload rejected",
}


class VmiTransport:
    def __init__(self, context):
        self.context = context

    def load(self, url):
        address = urlsplit(url)
        if (address.scheme != "https" or address.netloc != f"{HOST}:{PORT}"
                or not address.path.startswith("/isaf-uploader/") or address.fragment):
            raise SubmissionStatusError("VMI contract imports must use the DEMO uploader origin.")
        path = address.path + ("?" + address.query if address.query else "")
        data, _ = exchange(self.context, HOST, PORT, "GET", path, {"Accept": "text/xml, application/xml"})
        return data

    def post_xml(self, address, envelope, headers):
        from lxml import etree
        from requests import Response

        if address != ENDPOINT:
            raise SubmissionStatusError("The i.SAF operation must use the fixed DEMO uploader.")
        payload = etree.tostring(envelope, encoding="utf-8", xml_declaration=True)
        data, content_type = exchange(self.context, HOST, PORT, "POST", PATH, headers, payload)
        response = Response()
        response.status_code = 200
        response.headers["Content-Type"] = content_type
        response._content = data
        return response


class IsafDemo:
    def __init__(self, certificate, key, password=None):
        self.transport = VmiTransport(client_context(certificate, key, password))
        self.service = None
        self.lock = Lock()

    def _service(self):
        from zeep import Client, Settings

        with self.lock:
            if self.service is None:
                client = Client(ENDPOINT + "?wsdl", transport=self.transport,
                                settings=Settings(forbid_dtd=True, forbid_entities=True, forbid_external=False))
                for service in client.wsdl.services.values():
                    for port in service.ports.values():
                        if "CheckState" in port.binding.all():
                            self.service = client.create_service(port.binding.name, ENDPOINT)
                            return self.service
                raise SubmissionStatusError("VMI's DEMO WSDL does not expose CheckState.")
        return self.service

    def status(self, reference):
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,119}", reference):
            raise ValueError("Use one VMI tracking number from the upload receipt.")
        try:
            from zeep.exceptions import Error
        except ImportError:
            raise SubmissionStatusError("Install zeep in Core to use the i.SAF WSDL.") from None
        try:
            result = self._service().CheckState(trackingNumber=reference)
            code = result.state
            if result.operationStatus != "SUCCESS" or code not in STATES:
                raise SubmissionStatusError("VMI did not return a recognized state for this register file.")
            when = result.stateDate
            events = []
            if isinstance(when, datetime) and when.utcoffset() is not None:
                events.append({"type": STATES[code], "timestamp": when.astimezone(timezone.utc).isoformat()})
        except (Error, AttributeError, ValueError, TypeError, KeyError, OverflowError):
            raise SubmissionStatusError("Could not resolve the i.SAF contract or file state.") from None
        return {"state": STATES[code], "events": events}
