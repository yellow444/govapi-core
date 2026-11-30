"""Read the signed date and, when explicit, disposition of one public review request."""

from datetime import date
from http.client import HTTPException, HTTPSConnection
from io import BytesIO
import re

from adapters.public_register_http import fetch_official_document, system_curl
from adapters.submission_status import SubmissionStatusError
from public_case_watch import KENYA_REVIEW_STATES


HOST = "ppra.go.ke"
LIMIT = 4 * 1024 * 1024
REFERENCE = re.compile(r"([1-9][0-9]{0,7})\|([1-9][0-9]{0,3})/(20[0-9]{2})")
CASE = re.compile(r"^(?:1 )?REPUBLIC OF KENYA PUBLIC PROCUREMENT ADMINISTRATIVE REVIEW BOARD "
                  r"APPLICATION NO\.?\s*(\d+)\s*(?:/|OF)\s*(20\d\d)\b", re.I)
MONTHS = "January February March April May June July August September October November December".split()
DATE = re.compile(r"\bDated at Nairobi,? this (\d{1,2})(?:st|nd|rd|th)? day of "
                  r"(" + "|".join(MONTHS) + r"),? (20\d\d)\b", re.I)
# Scope the disposition to the Board's own operative paragraph and first order.
FIRST_ORDER = re.compile(r"^(?:\d+ )?(?:\d+\. )?In exercise of the powers conferred upon it by Section 173 "
                         r"of the Public Procurement and Asset Disposal Act, No\. 33 of 2015, "
                         r"the Board makes the following orders in the instant Request for Review\s*:"
                         r"\s*(?:A\.|[iI]\.) The Request for Review dated \d{1,2}(?:st|nd|rd|th)? "
                         r"(?:" + "|".join(MONTHS) + r"),? 20\d\d is hereby (struck out|dismissed)\.", re.I)


def _result(first, last, number, year):
    heading = CASE.match(" ".join(first.split()))
    last = " ".join(last.split())
    dates = list(DATE.finditer(last))
    if (not heading or heading.groups() != (number, year) or len(dates) != 1
            or not re.search(r"\b(?:PANEL )?CHAIRPERSON\b", last[dates[0].end():], re.I)
            or not re.search(r"\bSECRETARY\b", last[dates[0].end():], re.I)):
        raise SubmissionStatusError("The signed Board decision did not match the configured review application.")
    day, month, signed_year = dates[0].groups()
    try:
        signed_date = date(int(signed_year), MONTHS.index(month.title()) + 1, int(day)).isoformat()
    except ValueError:
        raise SubmissionStatusError("The signed decision date is invalid.") from None
    orders = FIRST_ORDER.findall(last[:dates[0].start()])
    key = orders[0].lower() if len(orders) == 1 else "published"
    return {"state": KENYA_REVIEW_STATES[key], "decision_date": signed_date, "events": []}


def _download(document):
    path = "/?mdocs-file=" + document
    if curl := system_curl():
        return fetch_official_document(curl, f"https://{HOST}{path}", LIMIT, "PPRA", "application/pdf")
    connection = HTTPSConnection(HOST, timeout=10)
    try:
        connection.request("GET", path, headers={"Accept": "application/pdf", "User-Agent": "GovAPI-Core/1"})
        response = connection.getresponse()
        if response.status != 200 or response.headers.get_content_type() != "application/pdf":
            raise SubmissionStatusError("The PPRA decision could not be read.")
        raw = response.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise SubmissionStatusError("The PPRA decision exceeded the read limit.")
        return raw
    except (HTTPException, OSError):
        raise SubmissionStatusError("The PPRA decision could not be read.") from None
    finally:
        connection.close()


class KenyaProcurementReview:
    def status(self, reference):
        match = REFERENCE.fullmatch(reference or "")
        if not match:
            raise ValueError("Use the numeric PPRA document ID and the application number/year separated by |.")
        try:
            from pypdf import PdfReader
            from pypdf.errors import PyPdfError
        except ImportError:
            raise SubmissionStatusError("Install pypdf in the Core environment.") from None
        raw = _download(match[1])
        if not raw.startswith(b"%PDF-"):
            raise SubmissionStatusError("PPRA did not return a PDF decision.")
        try:
            pdf = PdfReader(BytesIO(raw), strict=True)
            if pdf.is_encrypted or not 1 <= len(pdf.pages) <= 200:
                raise SubmissionStatusError("The supported decision has 1 to 200 unencrypted pages.")
            first = pdf.pages[0].extract_text()
            last = pdf.pages[-1].extract_text()
        except (PyPdfError, ValueError, KeyError, NotImplementedError, OSError, RecursionError):
            raise SubmissionStatusError("The PPRA decision format could not be read.") from None
        return _result(first, last, match[2], match[3])
