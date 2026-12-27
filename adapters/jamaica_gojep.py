"""Read one published contract award notice from Jamaica's GoJEP."""

from datetime import datetime
from hashlib import sha256
from html.parser import HTMLParser
from http.client import HTTPException, HTTPSConnection
from io import BytesIO
import re

from adapters.submission_status import SubmissionStatusError


HOST = "www.gojep.gov.jm"
BODY_LIMIT = 2 * 1024 * 1024
REFERENCE = re.compile(r"([1-9][0-9]{0,11})\|([A-Za-z0-9][A-Za-z0-9 ./_()-]{0,89})")
AWARD_DATE = re.compile(r"Date:\s*(\d{2}/\d{2}/\d{4})\s*\(dd/mm/yyyy\)", re.ASCII)
STATE = "Contract award notice published"
LIST = "/epps/viewCaNotices.do"
TENDER_LINK = "/epps/cft/prepareViewCfTWS.do?resourceId="
PDF_LINK = "/epps/notices/downloadNoticeForES.do?resourceId="
PDF_SUFFIX = "&noticeType=prompt.f306.contract&lang=EN"
MAX_PAGES = 5


def binding(reference):
    return sha256(f"jm|gojep|{reference}".encode()).hexdigest()


class _Awards(HTMLParser):
    def __init__(self, tender):
        super().__init__()
        self.tender = TENDER_LINK + tender
        self.table = False
        self.row = None
        self.matches = []
        self.next_page = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "table" and attrs.get("id") == "T01":
            self.table = True
        elif tag == "tr" and self.table:
            self.row = []
        elif tag == "a" and self.row is not None:
            self.row.append(attrs.get("href") or "")
        elif tag == "button" and attrs.get("id") == "nextNav":
            self.next_page = attrs.get("href")

    def handle_endtag(self, tag):
        if tag == "tr" and self.row is not None:
            if self.tender in self.row:
                self.matches.append(self.row)
            self.row = None
        elif tag == "table":
            self.table = False
            self.row = None


def _download(path, mime):
    connection = HTTPSConnection(HOST, timeout=12)
    try:
        connection.request("GET", path, headers={"Accept": mime, "User-Agent": "GovAPI-Core/1"})
        response = connection.getresponse()
        if response.status != 200 or response.headers.get_content_type() != mime:
            raise SubmissionStatusError("GoJEP did not return the expected public document.")
        raw = response.read(BODY_LIMIT + 1)
    except (OSError, HTTPException):
        raise SubmissionStatusError("The GoJEP document could not be read.") from None
    finally:
        connection.close()
    if len(raw) > BODY_LIMIT:
        raise SubmissionStatusError("The GoJEP document exceeds the size limit.")
    return raw


def _find_notice(tender):
    path = LIST
    for page in range(1, MAX_PAGES + 1):
        awards = _Awards(tender)
        awards.feed(_download(path, "text/html").decode("utf-8", errors="replace"))
        awards.close()
        if awards.matches:
            row = awards.matches[0]
            links = [href for href in row if href.startswith(PDF_LINK)]
            if (len(awards.matches) != 1 or len(links) != 1
                    or not re.fullmatch(re.escape(PDF_LINK)
                                        + r"[1-9][0-9]{0,11}" + re.escape(PDF_SUFFIX), links[0])):
                raise SubmissionStatusError("The GoJEP award notice link is missing or ambiguous.")
            return links[0]
        query = f"?d-16531-p={page + 1}"
        if awards.next_page != query:
            break
        path = LIST + query
    raise SubmissionStatusError("No matching award in the first five GoJEP pages. Use the PDF ID and tender reference.")


def _result(lines, expected_tender):
    if (lines.count("Contract Award Notice") != 1 or lines.count("Tender Reference Number:") != 1
            or lines.count("Contract award date") != 1):
        raise SubmissionStatusError("The notice has missing or ambiguous award fields.")
    try:
        tender = lines[lines.index("Tender Reference Number:") + 1]
        date = AWARD_DATE.fullmatch(lines[lines.index("Contract award date") + 1])
        if tender != expected_tender or not date:
            raise ValueError
        decision_date = datetime.strptime(date[1], "%d/%m/%Y").date().isoformat()
    except (ValueError, IndexError):
        raise SubmissionStatusError("The notice does not match the tender and award date.") from None
    return {"state": STATE, "decision_date": decision_date, "events": []}


class JamaicaContractAward:
    def status(self, reference):
        match = REFERENCE.fullmatch(reference or "")
        if not match and not re.fullmatch(r"[1-9][0-9]{0,11}", reference or ""):
            raise ValueError("Provide a procurement number or a notice resource ID and tender reference separated by |.")
        try:
            from pypdf import PdfReader
            from pypdf.errors import PyPdfError
        except ImportError:
            raise SubmissionStatusError("Install the GoJEP PDF dependency in the Core environment.") from None
        tender = match[2] if match else reference
        path = PDF_LINK + match[1] + PDF_SUFFIX if match else _find_notice(tender)
        raw = _download(path, "application/pdf")
        if not raw.startswith(b"%PDF-"):
            raise SubmissionStatusError("The GoJEP document is outside the supported PDF format or size.")
        try:
            pdf = PdfReader(BytesIO(raw), strict=True)
            if pdf.is_encrypted or not 1 <= len(pdf.pages) <= 10:
                raise SubmissionStatusError("The GoJEP award notice must have 1 to 10 unencrypted pages.")
            lines = [line.strip() for page in pdf.pages for line in page.extract_text().splitlines() if line.strip()]
        except (PyPdfError, ValueError, KeyError, NotImplementedError, OSError, RecursionError):
            raise SubmissionStatusError("The GoJEP PDF layout could not be read.") from None
        return _result(lines, tender)
