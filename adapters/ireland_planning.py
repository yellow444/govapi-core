"""Read one public An Coimisiún Pleanála case page.

This is deliberately a single-case reader.  It does not crawl the case search,
documents, parties, or the Commission's public-access files.
"""

from datetime import datetime
from html.parser import HTMLParser
from http.client import HTTPException, HTTPSConnection
import re

from adapters.submission_status import SubmissionStatusError


HOST = "www.pleanala.ie"
BODY_LIMIT = 512 * 1024
CASE_ID = re.compile(r"[0-9]{4,8}")
FIELDS = {"Case type", "Decision", "Date signed"}
OUTCOMES = {"grant permission with conditions": "Grant permission with conditions",
            "grant permission": "Grant permission", "refuse permission": "Refuse permission"}


class _CaseParser(HTMLParser):
    """Read the Commission's labelled summary fields and case-reference heading."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.heading_ids = []
        self.fields = {}
        self.field = None
        self.element = None
        self.role = None
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag not in ("p", "h3"):
            return
        classes = (dict(attrs).get("class") or "").split()
        self.role = None
        if tag == "h3" and "section-title" in classes:
            self.role = "heading"
        elif tag == "p" and "case-sub" in classes:
            self.role = "label"
        elif tag == "p" and "case-summary" in classes and self.field:
            self.role = "value"
        else:
            self.field = None
        self.element = tag
        self.parts = []

    def handle_data(self, data):
        if self.role:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag != self.element:
            return
        text = " ".join("".join(self.parts).split())
        if self.role == "heading":
            match = re.search(r"Case reference:\s*(?:PL|ACP|ABP)[A-Z0-9.-]*\.([0-9]+)\b", text)
            if match:
                self.heading_ids.append(match[1])
        elif self.role == "label":
            self.field = text if text in FIELDS else None
        elif self.role == "value":
            if self.field in self.fields:
                raise SubmissionStatusError("The Commission page has ambiguous decision fields.")
            self.fields[self.field] = text
            self.field = None
        self.element = self.role = None
        self.parts = []


def _parse_case(raw, reference):
    if len(raw) > BODY_LIMIT:
        raise SubmissionStatusError("The Commission case page exceeded the single-record limit.")
    parser = _CaseParser()
    try:
        parser.feed(raw.decode("utf-8"))
        parser.close()
        if (parser.heading_ids != [reference] or parser.fields.get("Case type") != "Planning Appeal"
                or not parser.fields.get("Decision")):
            raise ValueError
        decision_date = datetime.strptime(parser.fields["Date signed"], "%d/%m/%Y").date().isoformat()
    except (ValueError, KeyError, UnicodeError):
        raise SubmissionStatusError("No matching published planning appeal decision was found.") from None
    state = OUTCOMES.get(parser.fields["Decision"].casefold(), "Decision recorded")
    return {"state": state, "events": [], "decision_date": decision_date}


class IrelandPlanningCaseReader:
    """Fetch one official case record without redirects or multi-page crawling."""

    def status(self, reference):
        if not CASE_ID.fullmatch(reference or ""):
            raise ValueError("Use the numeric case reference shown by the Commission.")
        path = f"/en-ie/case/{reference}"
        connection = HTTPSConnection(HOST, timeout=10)
        try:
            connection.request("GET", path, headers={"Accept": "text/html", "User-Agent": "GovAPI-Core/1"})
            response = connection.getresponse()
            if response.status != 200:
                raise SubmissionStatusError("The Commission case page could not be read.")
            return _parse_case(response.read(BODY_LIMIT + 1), reference)
        except SubmissionStatusError:
            raise
        except (OSError, HTTPException):
            raise SubmissionStatusError("The Commission case page could not be read.") from None
        finally:
            connection.close()
