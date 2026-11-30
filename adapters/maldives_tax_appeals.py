"""Read one taxpayer appeal in an operator-selected public Tribunal register."""

import gzip
from html.parser import HTMLParser
from http.client import HTTPException, HTTPSConnection
from io import BytesIO
import re
from urllib.parse import urlsplit
import zlib

from adapters.public_register_http import fetch_official_html, system_curl
from adapters.submission_status import SubmissionStatusError


HOST = "www.tat.gov.mv"
LIMIT = 512 * 1024
REFERENCE = re.compile(r"(?:(completed|ongoing|returned):)?(TAT-CA-[A-Z]/[0-9]{4}/[0-9]{3})")
HEADERS = ["Number", "Claimant", "Respondent", "Date"]
STATES = {"completed": "Decision document listed in Completed register",
          "ongoing": "Appeal listed in Ongoing register",
          "returned": "Appeal listed in Returned register"}


class _Appeals(HTMLParser):
    def __init__(self, section, number):
        super().__init__(convert_charrefs=True)
        self.number = number
        self.expected = HEADERS + (["Download"] if section == "completed" else [])
        self.urls = []
        self.heading = None
        self.headings = []
        self.table = self.valid_header = False
        self.completed_tables = 0
        self.row = self.cell = None
        self.matches = []
        self.documents = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        classes = (a.get("class") or "").split()
        if tag == "link" and "canonical" in (a.get("rel") or "").lower().split():
            self.urls.append(a.get("href"))
        elif tag == "h1" and "page-title" in classes:
            self.heading = []
        elif tag == "table":
            self.table = "tat-table" in classes
            self.valid_header = False
        elif self.table and tag == "tr":
            self.row = []
            self.documents = []
        elif self.row is not None and tag in ("td", "th"):
            self.cell = []
        elif tag == "a" and self.row is not None and len(self.row) == 4 and self.cell is not None:
            self.documents.append(a.get("href") or "")

    def handle_data(self, text):
        if self.heading is not None:
            self.heading.append(text)
        if self.cell is not None:
            self.cell.append(text)

    def handle_endtag(self, tag):
        if tag == "h1" and self.heading is not None:
            self.headings.append(" ".join("".join(self.heading).split()))
            self.heading = None
        elif tag in ("td", "th") and self.cell is not None and self.row is not None:
            self.row.append(" ".join("".join(self.cell).split()))
            self.cell = None
        elif tag == "tr" and self.row is not None:
            if self.row == self.expected:
                self.valid_header = True
            elif self.valid_header and self.row and self.row[0] == self.number:
                self.matches.append((len(self.row), self.documents))
            self.row = None
        elif tag == "table":
            if self.table and self.valid_header:
                self.completed_tables += 1
            self.table = False


def _result(raw, section, number):
    if len(raw) > LIMIT:
        raise SubmissionStatusError("The Tribunal register exceeded the read limit.")
    parser = _Appeals(section, number)
    try:
        parser.feed(raw.decode("utf-8-sig"))
        parser.close()
        official_url = f"https://{HOST}/en/status/{section}-en/"
        if (parser.urls != [official_url] or parser.headings != [section.title()] or parser.completed_tables != 1
                or len(parser.matches) != 1
                or parser.matches[0][0] != len(parser.expected)):
            raise ValueError
        if section == "completed":
            links = parser.matches[0][1]
            if len(links) != 1:
                raise ValueError
            pdf = urlsplit(links[0])
            if pdf.scheme != "https" or pdf.netloc != HOST or not re.fullmatch(
                    r"/wp-content/uploads/[0-9]{4}/[0-9]{2}/[^/]+\.pdf", pdf.path, re.I):
                raise ValueError
    except (ValueError, UnicodeError):
        raise SubmissionStatusError("No unique matching appeal was found in the selected Tribunal register.") from None
    return {"state": STATES[section], "events": []}


class MaldivesTaxAppeal:
    def status(self, reference):
        match = REFERENCE.fullmatch(reference or "")
        if not match:
            raise ValueError("Use the entire TAT-CA appeal number with an optional public-register prefix.")
        section, number = match.groups()
        section = section or "completed"
        path = f"/en/status/{section}-en/"
        if curl := system_curl():
            raw = fetch_official_html(curl, f"https://{HOST}{path}", LIMIT, "Tax Appeal Tribunal")
            return _result(raw, section, number)
        connection = HTTPSConnection(HOST, timeout=10)
        try:
            connection.request("GET", path,
                               headers={"Accept": "text/html", "Accept-Encoding": "gzip", "User-Agent": "GovAPI-Core/1"})
            response = connection.getresponse()
            if response.status != 200 or response.headers.get_content_type() != "text/html":
                raise SubmissionStatusError("The public Tax Appeal Tribunal register could not be read.")
            raw = response.read(LIMIT + 1)
            if len(raw) > LIMIT:
                raise SubmissionStatusError("The Tribunal register exceeded the read limit.")
            if response.getheader("Content-Encoding", "identity").lower() == "gzip":
                with gzip.GzipFile(fileobj=BytesIO(raw)) as compressed:
                    raw = compressed.read(LIMIT + 1)
            return _result(raw, section, number)
        except (HTTPException, OSError, EOFError, zlib.error):
            raise SubmissionStatusError("The public Tax Appeal Tribunal register could not be read.") from None
        finally:
            connection.close()
