"""Read one dated Certificate of Environmental Clearance status from the EMA case register."""

from datetime import date
from html.parser import HTMLParser
from http.client import HTTPException, HTTPSConnection
import re

from adapters.public_register_http import fetch_official_html, system_curl
from adapters.submission_status import SubmissionStatusError


HOST = "www.ema.co.tt"
LIMIT = 256 * 1024
REFERENCE = re.compile(r"([1-9][0-9]{0,7})\|([0-9]{1,7}/(?:19|20)[0-9]{2})")
FIELDS = {f"cec_applications___{field}_ro": field for field in ("id", "cecnum", "status")}
LABELS = {"cec issued": "CEC issued", "ack/rfi letter": "Ack/RFI letter recorded",
          "clarification letter": "Clarification letter recorded"}
MONTHS = "January February March April May June July August September October November December".split()
MONTH_NUMBER = {label.casefold(): i for i, name in enumerate(MONTHS, 1) for label in (name, name[:3])}
DATED_STATUS = re.compile(r"(.+?)\s*:?\s+([0-9]{1,2})[ -]+([a-zA-Z]+)[ -]+((?:19|20)[0-9]{2})")


class CasePage(HTMLParser):
    def __init__(self, row):
        super().__init__()
        self.form = f"details_1_{row}"
        self.count = 0
        self.depth = 0
        self.field_depth = 0
        self.field = None
        self.fields = {}

    def handle_starttag(self, tag, attrs):
        if tag != "div":
            return
        attrs = dict(attrs)
        classes = (attrs.get("class") or "").split()
        if attrs.get("id") == self.form and "fabrikDetails" in classes:
            self.count += 1
            self.depth = 1
        elif self.depth:
            self.depth += 1
            key = FIELDS.get(attrs.get("id"))
            if key and "fabrikElementReadOnly" in classes:
                if key in self.fields or self.field:
                    raise SubmissionStatusError("The EMA case contains conflicting fields.")
                self.field, self.field_depth = key, self.depth
                self.fields[key] = []

    def handle_endtag(self, tag):
        if tag == "div" and self.depth:
            if self.depth == self.field_depth:
                self.field, self.field_depth = None, 0
            self.depth -= 1

    def handle_data(self, data):
        if self.field:
            self.fields[self.field].append(data)


def read_case(document, row, reference):
    page = CasePage(row)
    try:
        page.feed(document.decode("utf-8-sig"))
        page.close()
    except UnicodeError:
        raise SubmissionStatusError("The EMA page encoding could not be read.") from None
    fields = {key: " ".join(" ".join(parts).split()) for key, parts in page.fields.items()}
    if (page.count != 1 or page.depth or fields.get("id") != row or fields.get("cecnum") != reference):
        raise SubmissionStatusError("The EMA case did not match the configured row and CEC number.")
    match = DATED_STATUS.fullmatch(fields.get("status", ""))
    if not match or match[1].casefold() not in LABELS or match[3].casefold() not in MONTH_NUMBER:
        raise SubmissionStatusError("The EMA case does not have one supported dated status.")
    try:
        published = date(int(match[4]), MONTH_NUMBER[match[3].casefold()], int(match[2]))
    except ValueError:
        raise SubmissionStatusError("The EMA status date is invalid.") from None
    return {"state": LABELS[match[1].casefold()], "status_date": published.isoformat(), "events": [],
            "source": "Environmental Management Authority of Trinidad and Tobago"}


def fetch_case(row):
    path = f"/esummary/index.php/details/1/{row}"
    if curl := system_curl():
        return fetch_official_html(curl, f"https://{HOST}{path}", LIMIT, "EMA CEC")
    connection = HTTPSConnection(HOST, timeout=8)
    try:
        connection.request("GET", path, headers={"Accept": "text/html", "User-Agent": "GovAPI-Core/1"})
        response = connection.getresponse()
        if response.status != 200 or response.headers.get_content_type() != "text/html":
            raise SubmissionStatusError("The EMA register did not return a case page.")
        document = response.read(LIMIT + 1)
        if len(document) > LIMIT:
            raise SubmissionStatusError("The EMA case exceeded its read limit.")
        return document
    except (OSError, HTTPException):
        raise SubmissionStatusError("The EMA register could not be read.") from None
    finally:
        connection.close()


class TrinidadClearance:
    def status(self, reference):
        match = REFERENCE.fullmatch(reference)
        if not match:
            raise ValueError("Configure a numeric EMA row and the exact CEC number/year.")
        return read_case(fetch_case(match[1]), match[1], match[2])
