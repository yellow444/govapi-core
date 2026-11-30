"""Read a single decision row from Dominica's published district subdivision tables."""
from datetime import date
from io import BytesIO
import re

from adapters.public_decision_pdf import download_decision_pdf
from adapters.submission_status import SubmissionStatusError


HOST = "physicalplanning.gov.dm"
DISTRICTS = {"10", "20", "30", "40", "50", "60", "71", "72", "73", "81", "82", "83", "91", "92"}
SOURCE = "Dominica Physical Planning Division · district subdivision decisions"
FAIL = "The district register did not confirm one decision for this application, applicant and location."
FIRST_COLUMNS = ["NAME", "REFERENCE NUMBER", "LOCATION", "DECISION DATE"]
STATES = {"Approved": "Subdivision application recorded as approved", "Approval": "Subdivision application recorded as approved",
          "Disapproved": "Subdivision application recorded as disapproved", "Withdrawn": "Subdivision application recorded as withdrawn",
          "Pending": "Subdivision application recorded as pending in the published register"}


def selector(reference):
    parts = reference.split("|")
    if len(parts) != 4:
        raise ValueError("Select the district, application reference, applicant and location printed in the register.")
    district, number, name, location = parts
    if (district not in DISTRICTS or not number.startswith(district + "/") or len(number) > 90
            or any(not part or not part.isprintable() or part != " ".join(part.split()) or len(part) > 220
                   for part in (number, name, location))):
        raise ValueError("Use the complete printed reference, applicant and location for the selected district.")
    return district, number, name, location


def decision(value):
    match = re.fullmatch(r"(Approved|Approval|Disapproved|Withdrawn|Pending)(?:[ -]+(.+))?", value)
    if not match:
        raise SubmissionStatusError(FAIL)
    state, printed = match.groups()
    result = {"state": STATES[state]}
    if printed is None:
        return result
    if state == "Pending":
        raise SubmissionStatusError(FAIL)
    result["decision_date_printed"] = printed
    if re.fullmatch(r"[1-9][0-9]{3}", printed):
        return result
    parts = re.fullmatch(r"([0-9]{1,2})\s*([/-])\s*([0-9]{1,2})\s*\2\s*([0-9]{2}|[0-9]{4})", printed)
    if not parts:
        raise SubmissionStatusError(FAIL)
    day, _, month, year = parts.groups()
    try:
        # A two-digit year supports a day/month check but does not establish a century.
        checked = date(int(year) if len(year) == 4 else 2000 + int(year), int(month), int(day))
    except ValueError:
        raise SubmissionStatusError(FAIL) from None
    if len(year) == 4:
        result["decision_date"] = checked.isoformat()
    return result


def clean(value):
    return " ".join((value or "").split())


def find_decision(raw, district, number, name, location):
    try:
        import pdfplumber
        from pdfplumber.utils.exceptions import PdfminerException
        from pdfminer.psexceptions import PSException
    except ImportError:
        raise SubmissionStatusError("Install pdfplumber in the Core environment to read the district register.") from None
    title = f"District {district} Approved Subdivisions"
    records = []
    try:
        if not raw.startswith(b"%PDF-"):
            raise SubmissionStatusError(FAIL)
        with pdfplumber.open(BytesIO(raw)) as pdf:
            if not 1 <= len(pdf.pages) <= 64:
                raise SubmissionStatusError(FAIL)
            for page in pdf.pages:
                text = clean(page.extract_text())
                # The wide sheets spill the area column onto extra pages during printing.
                if not text or text.startswith("AREA TO BE SUBDIVIDED") and number not in text:
                    continue
                tables = page.extract_tables()
                main = [t for t in tables if len(t) >= 2 and t[0] and clean(t[0][0]) == title
                        and [clean(v) for v in t[1][:4]] == FIRST_COLUMNS]
                if len(main) != 1:
                    raise SubmissionStatusError(FAIL)
                for row in main[0][2:]:
                    if len(row) >= 4 and clean(row[1]) == number:
                        records.append(tuple(clean(value) for value in (row[0], row[2], row[3])))
    except (PdfminerException, PSException, ValueError, OSError, TypeError, IndexError, KeyError, RecursionError):
        raise SubmissionStatusError(FAIL) from None
    if len(records) != 1 or records[0][:2] != (name, location):
        raise SubmissionStatusError(FAIL)
    return decision(records[0][2])


class SubdivisionDecision:
    def status(self, reference):
        district, number, name, location = selector(reference)
        path = f"/images/SUBdistrict{district}.pdf"
        raw = download_decision_pdf(HOST, path, "Physical Planning Division")
        return {**find_decision(raw, district, number, name, location), "source": SOURCE,
                "source_url": f"https://{HOST}{path}", "retrieval": "live", "events": []}
