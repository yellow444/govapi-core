"""Match a Tanzanian procurement appeal and the decision linked in its fiscal-year register."""

from contextlib import closing
import hashlib
from http.client import HTTPSConnection, HTTPException
import re
from urllib.parse import quote, unquote, urlsplit

from adapters.philippines_mergers import DecisionsTable
from adapters.public_register_http import fetch_official_document, system_curl
from adapters.submission_status import SubmissionStatusError


HOST = "www.ppaa.go.tz"
REFERENCE = re.compile(r"(20\d\d)-(20\d\d)\|([1-9]\d{0,3})/(20\d\d)-(20\d\d)\|([a-f0-9]{64})", re.ASCII)
CASE = re.compile(r"APPEAL CASE NO\.?\s*(\d+) OF (20\d\d)\s*-\s*(20\d\d|\d\d)", re.I | re.ASCII)


class FiscalAppealsTable(DecisionsTable):
    def __init__(self):
        super().__init__(("#", "Kesi Namba", "Mlalamikaji", "Mlalamikiwa", "Pakua"))
        self.headings = []
        self.heading = None

    def handle_starttag(self, tag, attrs):
        super().handle_starttag(tag, attrs)
        if tag == "h4":
            self.heading = []

    def handle_data(self, data):
        super().handle_data(data)
        if self.heading is not None:
            self.heading.append(data)

    def handle_endtag(self, tag):
        super().handle_endtag(tag)
        if tag == "h4" and self.heading is not None:
            self.headings.append("".join(self.heading).strip())
            self.heading = None


def fetch(path, media_type, limit):
    if executable := system_curl():
        return fetch_official_document(executable, f"https://{HOST}{path}", limit, "PPAA", media_type)
    try:
        with closing(HTTPSConnection(HOST, timeout=12)) as client:
            client.request("GET", path, headers={"User-Agent": "GovAPI-Core/1", "Accept": media_type})
            response = client.getresponse()
            if response.status != 200 or response.headers.get_content_type() != media_type:
                raise SubmissionStatusError("PPAA returned an unexpected document.")
            raw = response.read(limit + 1)
    except (OSError, HTTPException):
        raise SubmissionStatusError("The PPAA register could not be read.") from None
    if len(raw) > limit:
        raise SubmissionStatusError("The PPAA document exceeded the read limit.")
    return raw


def decision_path(raw, edition, case):
    table = FiscalAppealsTable()
    table.feed(raw.decode("utf-8-sig"))
    table.close()
    if not table.complete or table.more or table.headings.count(edition) != 1 or len(table.tables) != 1:
        raise SubmissionStatusError("Expected one complete PPAA decision register for the selected fiscal year.")
    matches = []
    for row in table.tables[0]:
        if len(row) < 2:
            continue
        number = CASE.fullmatch(row[1][1])
        if number and (number[1], number[2], number[3][-2:]) == (case[0], case[1], case[2][-2:]):
            matches.append(row)
    if len(matches) != 1 or len(matches[0]) != 5 or len(matches[0][4][2]) != 1:
        raise SubmissionStatusError("Expected one appeal with one decision download.")
    url = urlsplit(matches[0][4][2][0])
    path = unquote(url.path, errors="strict")
    if (url.scheme != "https" or url.netloc != HOST or url.query or url.fragment
            or not re.fullmatch(r"/uploads/appeals/[0-9]+/[^/\\%?#\x00-\x1f\x7f]{1,235}\.pdf", path, flags=re.I)):
        raise SubmissionStatusError("The appeal must link to an original PPAA decision.")
    return quote(path, safe="/")


class TanzaniaAppeal:
    def status(self, reference):
        selection = REFERENCE.fullmatch(reference)
        if not selection or int(selection[2]) != int(selection[1]) + 1 or int(selection[5]) != int(selection[4]) + 1:
            raise ValueError("Configure the list year, case number/fiscal year and original PDF SHA-256.")
        edition = f"{selection[1]}-{selection[2]}"
        page = fetch("/appeals/" + edition, "text/html", 1024 * 1024)
        path = decision_path(page, edition, selection.group(3, 4, 5))
        pdf = fetch(path, "application/pdf", 8 * 1024 * 1024)
        if not pdf.startswith(b"%PDF-") or hashlib.sha256(pdf).hexdigest() != selection[6]:
            raise SubmissionStatusError("The file in the register does not match the selected original decision.")
        return {"state": "Appeal decision listed in PPAA register", "events": []}
