"""Read a selected corporation from an operator-saved RMI non-resident entity report."""
from datetime import date, datetime, time
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re

from adapters.public_decision_pdf import LIMIT, MONTHS
from adapters.submission_status import SubmissionStatusError
from public_case_watch import MH_ACTIVE, MH_SOURCE, mh_report_key


HEADER = ["REPUBLIC OF THE MARSHALL ISLANDS", "NON-RESIDENT ENTITY REPORT", "THIS IS NOT A STATEMENT OF GOOD STANDING"]
AS_OF = "The information provided in this application is real time and reflects the information as of "
PRINTED_DAY = r"[0-9]{2}-[A-Z]{3}-[0-9]{4}"
MONTH_ABBREVIATIONS = tuple(name[:3].upper() for name in MONTHS)
INVALID = "Expected the selected Active corporation in a one-page RMI non-resident entity report."


def selector(reference):
    parts = reference.split("|")
    if len(parts) != 5:
        raise ValueError("Choose the report digest, entity number, exact entity name, existence date and report time.")
    digest, number, name, existence, as_of = parts
    if (not re.fullmatch(r"[a-f0-9]{64}", digest) or not re.fullmatch(r"[0-9]{1,15}", number)
            or not 1 <= len(name) <= 200 or not name.isprintable() or name != " ".join(name.split())):
        raise ValueError("Use the digest, complete number and legal name of the selected corporation.")
    mh_report_key(existence, as_of)
    return parts


def binding(reference):
    selector(reference)
    return sha256(("mh|" + reference).encode()).hexdigest()


def printed_day(text):
    day, month, year = text.split("-")
    return date(int(year), MONTH_ABBREVIATIONS.index(month) + 1, int(day))


def report_status(text, number, name, existence, as_of):
    rows = [" ".join(line.split()) for line in text.splitlines() if line.strip()]
    if (len(rows) < 12 or rows[:3] != HEADER or any(rows.count(label) != 1 for label in HEADER)
            or rows[4] != "(GMT +00:00)" or rows[5:9] != ["Entity Number: " + number,
                "Entity Name: " + name, "Entity Type: Corporation", "Entity Status: Active"]
            or rows[10] != "REGISTERED AGENT INFORMATION"):
        raise SubmissionStatusError(INVALID)
    if any(sum(row.startswith(label) for row in rows) != 1 for label in
           (AS_OF, "Entity Number:", "Entity Name:", "Entity Type:", "Entity Status:", "Existence Date:")):
        raise SubmissionStatusError(INVALID)
    report = re.fullmatch(re.escape(AS_OF) + f"({PRINTED_DAY}) (0[1-9]|1[0-2]):([0-5][0-9]):([0-5][0-9]) (AM|PM)", rows[3])
    entity = re.fullmatch(f"Existence Date: ({PRINTED_DAY})", rows[9])
    if not report or not entity:
        raise SubmissionStatusError(INVALID)
    try:
        hour = int(report[2]) % 12 + (12 if report[5] == "PM" else 0)
        clock = time(hour, int(report[3]), int(report[4]))
        stamp = datetime.combine(printed_day(report[1]), clock).isoformat() + "Z"
        day = printed_day(entity[1]).isoformat()
    except ValueError:
        raise SubmissionStatusError(INVALID) from None
    if stamp != as_of or day != existence:
        raise SubmissionStatusError(INVALID)
    return {"state": MH_ACTIVE, "source": MH_SOURCE, "existence_date": day, "report_as_of": stamp, "events": []}


class MarshallEntityReport:
    def __init__(self, directory):
        self.directory = Path(directory).resolve()
        if self.directory.is_relative_to(Path(__file__).resolve().parents[1]) or not self.directory.is_dir():
            raise ValueError("Set GOVAPI_MH_REPORT_DIR to an existing private directory outside Core.")

    def status(self, reference):
        digest, number, name, existence, as_of = selector(reference)
        path = (self.directory / (digest + ".pdf")).resolve()
        if path.parent != self.directory or not path.is_file():
            raise SubmissionStatusError("The selected RMI report is unavailable in the private directory.")
        try:
            with path.open("rb") as stream:
                data = stream.read(LIMIT + 1)
        except OSError:
            raise SubmissionStatusError("The selected RMI report could not be read.") from None
        if len(data) > LIMIT or not data.startswith(b"%PDF-") or sha256(data).hexdigest() != digest:
            raise SubmissionStatusError("The selected RMI report differs from its pinned PDF.")
        try:
            from pypdf import PdfReader
            from pypdf.errors import PyPdfError
        except ImportError:
            raise SubmissionStatusError("Install pypdf in Core to read the RMI report.") from None
        try:
            pdf = PdfReader(BytesIO(data), strict=True)
            if pdf.is_encrypted or len(pdf.pages) != 1:
                raise ValueError
            text = pdf.pages[0].extract_text(extraction_mode="layout")
            if not text or len(text) > 96000:
                raise ValueError
        except (PyPdfError, ValueError, TypeError, OSError, IndexError, KeyError, NotImplementedError, RecursionError):
            raise SubmissionStatusError(INVALID) from None
        return report_status(text, number, name, existence, as_of)
