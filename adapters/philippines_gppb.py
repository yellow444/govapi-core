"""Read one procurement opinion's applicability label from the GPPB-TSO register."""

from html.parser import HTMLParser
from http.client import HTTPException, HTTPSConnection
import re

from adapters.submission_status import SubmissionStatusError


HOST = "www.gppb.gov.ph"
PATH = "/non-policy-matter/"
LIMIT = 2 * 1024 * 1024
NUMBER = re.compile(r"[0-9]{3}-[0-9]{4}")
ROW_NUMBER = re.compile(r"(?:NPM No\.\s*)?([0-9]{3}-[0-9]{4})", re.I)
HEADERS = ["NPM Number", "Title", "Requesting Agency", "Remarks"]


class _OpinionTables(HTMLParser):
    def __init__(self, reference):
        super().__init__(convert_charrefs=True)
        self.reference = reference
        self.table_depth = 0
        self.register = False
        self.row = None
        self.cell = None
        self.matches = []

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.table_depth += 1
            if self.table_depth == 1:
                self.register = False
        if self.table_depth != 1:
            return
        if tag == "tr":
            self.row = []
        elif tag in ("td", "th") and self.row is not None:
            self.cell = []

    def handle_data(self, data):
        if self.table_depth == 1 and self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if self.table_depth == 1:
            if tag in ("td", "th") and self.cell is not None and self.row is not None:
                self.row.append(" ".join("".join(self.cell).split()))
                self.cell = None
            elif tag == "tr" and self.row is not None:
                if self.row == HEADERS:
                    self.register = True
                elif self.register and len(self.row) == len(HEADERS):
                    match = ROW_NUMBER.fullmatch(self.row[0])
                    if match and match[1] == self.reference:
                        self.matches.append(self.row[-1])
                self.row = self.cell = None
        if tag == "table" and self.table_depth:
            self.table_depth -= 1


def _result(raw, reference):
    if len(raw) > LIMIT:
        raise SubmissionStatusError("The GPPB register exceeded the read limit.")
    parser = _OpinionTables(reference)
    try:
        parser.feed(raw.decode("utf-8-sig"))
        parser.close()
    except UnicodeError:
        raise SubmissionStatusError("The GPPB register encoding could not be read.") from None
    if len(parser.matches) != 1:
        raise SubmissionStatusError("The GPPB register did not return one matching opinion.")
    remark = parser.matches[0].casefold()
    if not remark:
        state = "Opinion listed without an applicability remark"
    elif remark == "applicable":
        state = "Opinion marked applicable"
    elif re.match(r"^not applicable(?:$|\s*[-–—.:])", remark):
        state = "Opinion marked not applicable"
    else:
        state = "Opinion listed with remarks"
    return {"state": state, "events": []}


class PhilippinesProcurementOpinion:
    def status(self, reference):
        if not NUMBER.fullmatch(reference or ""):
            raise ValueError("Use the three-digit NPM opinion number followed by a hyphen and its year.")
        connection = HTTPSConnection(HOST, timeout=12)
        try:
            connection.request("GET", PATH, headers={"Accept": "text/html", "User-Agent": "GovAPI-Core/1",
                                                    "Connection": "close"})
            response = connection.getresponse()
            if response.status != 200 or response.headers.get_content_type() != "text/html":
                raise SubmissionStatusError("The public GPPB register could not be read.")
            return _result(response.read(LIMIT + 1), reference)
        except (HTTPException, OSError):
            raise SubmissionStatusError("The public GPPB register could not be read.") from None
        finally:
            connection.close()


class PhilippinePublicRecord:
    def status(self, reference):
        if reference.startswith("merger:"):
            from adapters.philippines_mergers import PhilippinesMergerDecision

            result = PhilippinesMergerDecision().status(reference)
            return dict(result, kind="PCC merger decision")
        result = PhilippinesProcurementOpinion().status(reference)
        return dict(result, kind="GPPB procurement opinion")
