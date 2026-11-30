"""Match the Commission article and first page of one published English RTI appeal order."""

from datetime import datetime
from html.parser import HTMLParser
from http.client import HTTPException, HTTPSConnection
from io import BytesIO
import re
from urllib.parse import quote, unquote, urljoin, urlsplit

from adapters.public_register_http import fetch_official_document, system_curl
from adapters.submission_status import SubmissionStatusError
from public_case_watch import SRI_LANKA_RTI_ORDER


HOST = "www.rticommission.lk"
REFERENCE = re.compile(r"([1-9][0-9]{0,6})\|([0-9]{1,5}/20[0-9]{2})")
HEADLINE = re.compile(r"\bRTI\s+NO\s*\.?\s*([0-9]{1,5}/20[0-9]{2})\s*\)?\s*$", re.I)
ORDER_NUMBER = re.compile(r"\bRTIC\s+App\s*/\s*No\.?\s*:\s*([0-9]{1,5}/20[0-9]{2})\b", re.I)
ORDER_DATE = re.compile(r"\bDecided on\s*:\s*([0-9]{2}\.[0-9]{2}\.[0-9]{4})\b", re.I)


class _Article(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.heading = None
        self.headings = []
        self.body_depth = 0
        self.links = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "h2" and a.get("itemprop") == "headline":
            self.heading = []
        if tag == "div":
            if a.get("itemprop") == "articleBody":
                self.body_depth = 1
            elif self.body_depth:
                self.body_depth += 1
        if self.body_depth and tag == "a" and a.get("href"):
            self.links.append(a["href"])

    def handle_endtag(self, tag):
        if tag == "h2" and self.heading is not None:
            self.headings.append(" ".join("".join(self.heading).split()))
            self.heading = None
        if tag == "div" and self.body_depth:
            self.body_depth -= 1

    def handle_data(self, data):
        if self.heading is not None:
            self.heading.append(data)


def _order_path(html, number):
    page = _Article()
    try:
        page.feed(html.decode("utf-8-sig"))
        page.close()
    except UnicodeError:
        raise SubmissionStatusError("The Commission article encoding could not be read.") from None
    match = HEADLINE.search(page.headings[0]) if len(page.headings) == 1 else None
    if not match or match[1] != number:
        raise SubmissionStatusError("The Commission article did not match the configured appeal.")
    paths = []
    for link in page.links:
        url = urlsplit(urljoin(f"https://{HOST}/web/", link))
        path = unquote(url.path)
        if (url.scheme == "https" and url.netloc == HOST and not url.query and not url.fragment
                and re.fullmatch(r"/web/images/pdf/RTI20[0-9]{2}/[^/\\\x00-\x1f]+\.pdf", path, re.I)):
            paths.append(quote(path, safe="/"))
    if len(paths) != 1:
        raise SubmissionStatusError("The Commission article must link one dated-directory order PDF.")
    return paths[0]


def _result(text, number):
    text = " ".join(text.split())
    dates = ORDER_DATE.findall(text)
    if ORDER_NUMBER.findall(text) != [number] or len(dates) != 1:
        raise SubmissionStatusError("The order did not match one appeal number and one decision date.")
    try:
        decision_date = datetime.strptime(dates[0], "%d.%m.%Y").date().isoformat()
    except ValueError:
        raise SubmissionStatusError("The Commission order contains an invalid decision date.") from None
    return {"state": SRI_LANKA_RTI_ORDER, "decision_date": decision_date, "events": []}


def _download(path, media_type, limit):
    if curl := system_curl():
        return fetch_official_document(curl, f"https://{HOST}{path}", limit, "RTI Commission", media_type)
    connection = HTTPSConnection(HOST, timeout=8)
    try:
        connection.request("GET", path, headers={"Accept": media_type, "User-Agent": "GovAPI-Core/1"})
        response = connection.getresponse()
        if response.status != 200 or response.headers.get_content_type() != media_type:
            raise SubmissionStatusError("The Commission document could not be read.")
        raw = response.read(limit + 1)
        if len(raw) > limit:
            raise SubmissionStatusError("The Commission document exceeded its read limit.")
        return raw
    except (HTTPException, OSError):
        raise SubmissionStatusError("The Commission document could not be read.") from None
    finally:
        connection.close()


class SriLankaRtiOrder:
    def status(self, reference):
        match = REFERENCE.fullmatch(reference or "")
        if not match:
            raise ValueError("Provide the numeric Commission article ID and RTI appeal number separated by |.")
        try:
            from pypdf import PdfReader
            from pypdf.errors import PyPdfError
        except ImportError:
            raise SubmissionStatusError("Install pypdf in the Core environment.") from None
        html = _download("/web/index.php?option=com_content&view=article&id=" + match[1] + "&lang=en",
                         "text/html", 512 * 1024)
        raw = _download(_order_path(html, match[2]), "application/pdf", 4 * 1024 * 1024)
        if not raw.startswith(b"%PDF-"):
            raise SubmissionStatusError("The Commission did not return a PDF.")
        try:
            pdf = PdfReader(BytesIO(raw), strict=True)
            if pdf.is_encrypted or not 1 <= len(pdf.pages) <= 75:
                raise SubmissionStatusError("The supported order has 1 to 75 unencrypted pages.")
            text = pdf.pages[0].extract_text()
        except (PyPdfError, ValueError, KeyError, NotImplementedError, OSError, RecursionError):
            raise SubmissionStatusError("The Commission order format could not be read.") from None
        return _result(text, match[2])
