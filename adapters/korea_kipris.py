"""Read one document from one Korean patent application's KIPRISPlus history."""

from contextlib import closing
from datetime import datetime
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
from pathlib import Path
import re
from urllib.parse import urlencode
from xml.etree import ElementTree as ET

from adapters.submission_status import SubmissionStatusError
from korean_document_events import LABELS, SOURCES


HOST = "plus.kipris.or.kr"
OPERATION = "/openapi/rest/RelatedDocsonfilePatService/relatedDocsonfileInfo"
LIMIT = 2 * 1024 * 1024
RECORDS = {
    ("특허출원서", "Patent Application", "수리", "Accepted"): "accepted",
    ("의견제출통지서", "Notification of reason for refusal", "발송처리완료", "Completion of Transmission"): "notice",
    ("등록결정서", "Decision to grant", "발송처리완료", "Completion of Transmission"): "grant",
}


def parse_reference(value):
    match = re.fullmatch(r"(live|saved|example):(10[0-9]{11})\|([0-9]{15})(?:\|([a-f0-9]{64}))?", value)
    if not match or (match[1] == "live") == bool(match[4]):
        raise ValueError("Select one application and document. Local XML also needs its SHA-256.")
    return match.groups()


def document_binding(reference):
    parse_reference(reference)
    return sha256(("kr|kipris|" + reference).encode()).hexdigest()


def single(node, name):
    matches = node.findall(name)
    if len(matches) != 1:
        raise ValueError
    return matches[0]


def field(node, name):
    value = single(node, name)
    if len(value):
        raise ValueError
    return (value.text or "").strip()


def parse_history(raw, application, document):
    try:
        text = raw.decode("utf-8-sig")
        if len(raw) > LIMIT or "\x00" in text or re.search(r"<!\s*(DOCTYPE|ENTITY)\b", text, re.I):
            raise ValueError
        root = ET.fromstring(text)
        header = single(root, "header")
        if root.tag != "response" or field(header, "resultCode") or field(header, "resultMsg"):
            raise ValueError
        items = single(single(root, "body"), "items")
        selected = []
        for row in items:
            if row.tag != "relateddocsonfileInfo" or field(row, "applicationNumber") != application:
                raise ValueError
            number = field(row, "documentNumber")
            if not re.fullmatch(r"[0-9]{15}", number):
                raise ValueError
            if number == document:
                selected.append(row)
        row, = selected
        if field(row, "step") != "출원":
            raise ValueError
        event = RECORDS[tuple(field(row, k) for k in ("documentTitle", "documentTitleEng", "status", "statusEng"))]
        day = field(row, "documentDate")
        if not re.fullmatch(r"[0-9]{8}", day):
            raise ValueError
        return LABELS[event], datetime.strptime(day, "%Y%m%d").date().isoformat()
    except (ValueError, KeyError, ET.ParseError):
        raise SubmissionStatusError("The XML does not establish the selected document and its recorded date.") from None


class KiprisDocument:
    def __init__(self, key, directory, references):
        modes = {parse_reference(value.strip())[0] for value in references.values()}
        self.key = key
        if "live" in modes and not re.fullmatch(r"[A-Za-z0-9+=/._~-]{1,512}", key):
            raise ValueError("Set GOVAPI_KR_KIPRIS_KEY to the raw key for the selected Open API product.")
        self.directory = None
        if modes - {"live"}:
            self.directory = Path(directory).expanduser().resolve()
            if (not directory or not self.directory.is_dir()
                    or any((d / ".git").exists() for d in (self.directory, *self.directory.parents))):
                raise ValueError("Set GOVAPI_KR_HISTORY_DIR to the private XML directory outside Git.")

    def status(self, reference):
        mode, application, document, digest = parse_reference(reference)
        try:
            if mode == "live":
                query = urlencode({"applicationNumber": application, "accessKey": self.key})
                with closing(HTTPSConnection(HOST, timeout=10)) as connection:
                    connection.request("GET", OPERATION + "?" + query, headers={"Accept": "application/xml, text/xml"})
                    with connection.getresponse() as response:
                        if response.status != 200 or response.headers.get_content_type() not in ("text/xml", "application/xml"):
                            raise SubmissionStatusError("KIPRISPlus did not return XML for this product.")
                        raw = response.read(LIMIT + 1)
            else:
                path = self.directory / (digest + ".xml")
                if path.resolve() != path:
                    raise ValueError
                with path.open("rb") as source:
                    raw = source.read(LIMIT + 1)
                if sha256(raw).hexdigest() != digest:
                    raise ValueError
        except (ValueError, HTTPException, OSError):
            raise SubmissionStatusError("The configured KIPRISPlus source could not be read.") from None
        state, day = parse_history(raw, application, document)
        return {"state": state, "document_date": day, "source": SOURCES[mode], "events": [],
                "environment": "demo" if mode == "example" else "prod"}
