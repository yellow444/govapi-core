"""Read one procurement opinion's applicability label from the GPPB-TSO register.

By default every lookup fetches the official register. For an offline read, set
GOVAPI_PH_GPPB_SNAPSHOT to the complete HTML saved from the register outside
Git as gppb-YYYY-MM-DD.html. The operator supplies the date they retrieved the
file. Its canonical link and table structure identify the expected page format;
the file is locally editable. Snapshot results carry source and retrieved_on.
"""

from html.parser import HTMLParser
from http.client import HTTPException, HTTPSConnection
from datetime import date
from pathlib import Path
import os
import re
import subprocess

from adapters.submission_status import SubmissionStatusError


HOST = "www.gppb.gov.ph"
PATH = "/non-policy-matter/"
LIMIT = 2 * 1024 * 1024
NUMBER = re.compile(r"[0-9]{3}-[0-9]{4}")
ROW_NUMBER = re.compile(r"(?:NPM No\.\s*)?([0-9]{3}-[0-9]{4})", re.I)
HEADERS = ["NPM Number", "Title", "Requesting Agency", "Remarks"]
SNAPSHOT_NAME = re.compile(r"gppb-([0-9]{4}-[0-9]{2}-[0-9]{2})\.html")


class _OpinionTables(HTMLParser):
    def __init__(self, reference):
        super().__init__(convert_charrefs=True)
        self.reference = reference
        self.table_depth = 0
        self.register = False
        self.row = None
        self.cell = None
        self.matches = []
        self.canonical = []
        self.completed = False

    def handle_starttag(self, tag, attrs):
        if tag == "link":
            attributes = dict(attrs)
            if "canonical" in (attributes.get("rel") or "").casefold().split():
                self.canonical.append(attributes.get("href"))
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
        if tag == "html" and not self.table_depth:
            self.completed = True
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
    if not parser.completed or parser.canonical != [f"https://{HOST}{PATH}"]:
        raise SubmissionStatusError("The full HTML page of the official GPPB opinion register is required.")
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


def _saved_result(filename, reference):
    path = Path(filename)
    match = SNAPSHOT_NAME.fullmatch(path.name)
    try:
        if not match or not path.is_file():
            raise ValueError
        retrieved_on = date.fromisoformat(match[1])
        if retrieved_on > date.today():
            raise ValueError
        with path.open("rb") as source:
            result = _result(source.read(LIMIT + 1), reference)
    except (OSError, ValueError):
        raise SubmissionStatusError("Use an existing gppb-YYYY-MM-DD.html named for its retrieval date.") from None
    return {**result, "source": "GPPB operator-saved register", "retrieved_on": retrieved_on.isoformat()}


def _live_document(response):
    raw = bytearray()
    while len(raw) <= LIMIT:
        part = response.read1(min(65536, LIMIT + 1 - len(raw)))
        if not part:
            break
        prior_end = len(raw)
        raw.extend(part)
        if b"</html>" in raw[max(0, prior_end - 6):].lower():
            break
    return raw


def _curl_document(executable):
    # Bound both the HTTP transfer and the expanded bytes arriving over the pipe.
    command = [str(executable), "-q", "--silent", "--fail", "--proto", "=https",
               "--no-location", "--max-redirs", "0", "--compressed", "--max-time", "6",
               "--max-filesize", str(LIMIT), "--write-out", "\n%{http_code} %{content_type}",
               f"https://{HOST}{PATH}"]
    try:
        for attempt in range(2):
            with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)) as process:
                try:
                    output = process.stdout.read(LIMIT + 257)
                    if len(output) > LIMIT + 256:
                        raise SubmissionStatusError("The GPPB register exceeded the read limit.")
                    code = process.wait(timeout=1)
                finally:
                    if process.poll() is None:
                        process.kill()
            if code == 0:
                break
            # curl 28 is a transport timeout. HTTP refusals must end the lookup.
            if code != 28 or attempt:
                raise SubmissionStatusError("The public GPPB register could not be read.")
    except (OSError, subprocess.TimeoutExpired):
        raise SubmissionStatusError("The public GPPB register could not be read.") from None
    raw, _, metadata = output.rpartition(b"\n")
    if metadata.split(b";", 1)[0].lower() != b"200 text/html":
        raise SubmissionStatusError("The public GPPB register did not return an HTML page.")
    return raw


class PhilippinesProcurementOpinion:
    def status(self, reference):
        if not NUMBER.fullmatch(reference or ""):
            raise ValueError("Use the three-digit NPM opinion number followed by a hyphen and its year.")
        if snapshot := os.environ.get("GOVAPI_PH_GPPB_SNAPSHOT"):
            return _saved_result(snapshot, reference)
        if os.name == "nt" and (root := os.environ.get("SystemRoot")):
            curl = Path(root) / "System32" / "curl.exe"
            if curl.is_absolute() and curl.is_file():
                return _result(_curl_document(curl), reference)
        connection = HTTPSConnection(HOST, timeout=12)
        try:
            connection.request("GET", PATH, headers={"Accept": "text/html", "User-Agent": "GovAPI-Core/1",
                                                    "Connection": "close"})
            response = connection.getresponse()
            if response.status != 200 or response.headers.get_content_type() != "text/html":
                raise SubmissionStatusError("The public GPPB register could not be read.")
            return _result(_live_document(response), reference)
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
