"""Read explicitly dated merger decisions listed by the Philippine Competition Commission."""

from contextlib import closing
from datetime import date, datetime, timezone
from html.parser import HTMLParser
from http.client import HTTPException, HTTPSConnection, IncompleteRead
import os
from pathlib import Path
import re
from time import monotonic
from urllib.parse import urlencode, urlsplit

from adapters.submission_status import SubmissionStatusError


HOST = "www.phcc.gov.ph"
INDEX = "/resource-category/commission-decisions"
LIMIT = 512 * 1024
REFERENCE = re.compile(r"merger:(M-20[0-9]{2}-[0-9]{3})(?:\|snapshot:([0-9]{4}-[0-9]{2}-[0-9]{2}))?")
SNAPSHOT_SOURCE = "Saved Philippine Competition Commission index (operator-recorded retrieval date)"
MONTHS = "January February March April May June July August September October November December".split()
TITLE = re.compile(
    r"\[PCC Case No\. (M-20[0-9]{2}-[0-9]{3})\] Commission Decision No\. [0-9]+-M-(20[0-9]{2}) "
    r"dated ([0-9]{1,2}) ([A-Z][a-z]+) (20[0-9]{2})(?: In the Matter of .+)?"
)


class DecisionsTable(HTMLParser):
    def __init__(self, headers=("Name", "Category", "View")):
        super().__init__()
        self.headers = [("th", label) for label in headers]
        self.tables = []
        self.rows = self.row = self.cell = None
        self.more = False
        self.complete = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a" and "next" in (attrs.get("rel") or "").split():
            self.more = True
        if tag == "table":
            self.rows = []
        elif tag == "tr" and self.rows is not None:
            self.row = []
        elif tag in ("td", "th") and self.row is not None:
            self.cell = (tag, [], [])
        elif tag == "a" and self.cell is not None and attrs.get("href"):
            self.cell[2].append(attrs["href"])

    def handle_data(self, data):
        if self.cell is not None:
            self.cell[1].append(data)

    def handle_endtag(self, tag):
        if tag == "html":
            self.complete = True
        elif self.cell is not None and tag == self.cell[0]:
            kind, parts, links = self.cell
            self.row.append((kind, " ".join("".join(parts).split()), links))
            self.cell = None
        elif tag == "tr" and self.rows is not None and self.row is not None:
            self.rows.append(self.row)
            self.row = None
        elif tag == "table" and self.rows is not None:
            if self.rows and [(kind, text) for kind, text, _ in self.rows[0]] == self.headers:
                self.tables.append(self.rows[1:])
            self.rows = self.row = self.cell = None


def merger_decision(raw, case):
    if len(raw) > LIMIT:
        raise SubmissionStatusError("The PCC decision index exceeded the size limit.")
    parser = DecisionsTable()
    try:
        parser.feed(raw.decode("utf-8-sig"))
        parser.close()
    except (UnicodeError, ValueError):
        raise SubmissionStatusError("Could not read the PCC decision index.") from None
    if len(parser.tables) != 1 or parser.more or not parser.complete:
        raise SubmissionStatusError("Expected one complete PCC decision results table.")
    case_marker = re.compile(r"(?<![A-Za-z0-9-])" + re.escape(case) + r"(?![A-Za-z0-9-])")
    matches = [row for row in parser.tables[0] if row and case_marker.search(row[0][1])]
    if len(matches) != 1:
        raise SubmissionStatusError("Expected one published decision for the selected merger case.")
    row = matches[0]
    if (len(row) != 3 or any(cell[0] != "td" for cell in row)
            or row[1][1] != "Commission Decisions" or len(row[2][2]) != 1):
        raise SubmissionStatusError("The PCC entry lacks an unambiguous decision attachment.")
    try:
        link = urlsplit(row[2][2][0])
    except ValueError:
        raise SubmissionStatusError("The PCC attachment address is invalid.") from None
    title = TITLE.fullmatch(row[0][1])
    if (link.scheme != "https" or link.netloc != HOST or not link.path.startswith("/storage/pdf-resources/")
            or not link.path.lower().endswith(".pdf") or link.query or link.fragment
            or not title or title[1] != case or title[2] != title[5]):
        raise SubmissionStatusError("The selected entry does not identify a dated PCC merger decision.")
    try:
        decided = date(int(title[5]), MONTHS.index(title[4]) + 1, int(title[3]))
    except ValueError:
        raise SubmissionStatusError("The PCC decision date is invalid.") from None
    return {"state": "Commission decision published", "decision_date": decided.isoformat(), "events": []}


def read_saved_decision(case, retrieved_on):
    try:
        retrieved = date.fromisoformat(retrieved_on)
    except ValueError:
        raise ValueError("Use the UTC download date for the saved PCC index.") from None
    if retrieved > datetime.now(timezone.utc).date():
        raise ValueError("The saved index cannot have a future download date.")
    setting = os.environ.get("GOVAPI_PH_PCC_SNAPSHOT_DIR")
    if not setting or not Path(setting).is_absolute():
        raise ValueError("Configure an absolute external PCC snapshot directory.")
    root = Path(setting).resolve()
    checkout = Path(__file__).resolve().parents[1]
    path = (root / retrieved_on / (case + ".html")).resolve()
    if root.is_relative_to(checkout) or not path.is_relative_to(root) or path.is_relative_to(checkout):
        raise ValueError("Keep PCC snapshots outside the Core checkout.")
    try:
        with path.open("rb") as source:
            raw = source.read(LIMIT + 1)
    except OSError:
        raise SubmissionStatusError("The explicitly selected local PCC snapshot is unavailable.") from None
    result = merger_decision(raw, case)
    if result["decision_date"] > retrieved_on:
        raise SubmissionStatusError("The decision date is later than the snapshot's download date.")
    return {**result, "source": SNAPSHOT_SOURCE, "retrieved_on": retrieved_on}


def seconds_left(deadline):
    remaining = deadline - monotonic()
    if remaining <= 0:
        raise TimeoutError
    return remaining


def fetch_decisions(case, deadline):
    with closing(HTTPSConnection(HOST, timeout=seconds_left(deadline))) as connection:
        connection.connect()
        sock = connection.sock
        sock.settimeout(seconds_left(deadline))
        path = INDEX + "?" + urlencode({"keyword": case})
        connection.request("GET", path, headers={"Accept": "text/html", "User-Agent": "GovAPI-Core/1"})
        sock.settimeout(seconds_left(deadline))
        with connection.getresponse() as response:
            if response.status != 200 or response.headers.get_content_type() != "text/html":
                raise SubmissionStatusError("The PCC decision index is unavailable.")
            # Stop at complete HTML. The origin can delay its final HTTP chunk.
            raw = bytearray()
            while len(raw) <= LIMIT:
                sock.settimeout(seconds_left(deadline))
                part = response.read1(min(16384, LIMIT + 1 - len(raw)))
                if not part:
                    break
                start = max(0, len(raw) - len(b"</html>") + 1)
                raw.extend(part)
                if b"</html>" in raw[start:]:
                    break
            return raw


class PhilippinesMergerDecision:
    def status(self, reference):
        match = REFERENCE.fullmatch(reference) if isinstance(reference, str) else None
        if not match:
            raise ValueError("Configure the complete Philippine merger case number under a local alias.")
        if match[2]:
            return read_saved_decision(match[1], match[2])
        # Leave headroom inside the 20-second Bell and MCP loopback timeouts.
        started = monotonic()
        try:
            try:
                raw = fetch_decisions(match[1], started + 5)
            except (TimeoutError, ConnectionError, IncompleteRead):
                raw = fetch_decisions(match[1], started + 11)
        except (OSError, HTTPException):
            raise SubmissionStatusError("Could not reach the Philippine Competition Commission.") from None
        return merger_decision(raw, match[1])
