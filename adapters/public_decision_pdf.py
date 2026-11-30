"""Fetch selected text pages from a publisher's fixed HTTPS decision URL."""

from datetime import date
from http.client import HTTPException, HTTPSConnection
from io import BytesIO

from adapters.public_register_http import fetch_official_document, system_curl
from adapters.submission_status import SubmissionStatusError


LIMIT = 4 * 1024 * 1024
MONTHS = "January February March April May June July August September October November December".split()


def signed_date(day, month, year):
    try:
        return date(int(year), MONTHS.index(month.title()) + 1, int(day)).isoformat()
    except ValueError:
        raise SubmissionStatusError("The signed decision date is invalid.") from None


def download_decision_pdf(host, path, label):
    if curl := system_curl():
        return fetch_official_document(curl, f"https://{host}{path}", LIMIT, label, "application/pdf")
    connection = HTTPSConnection(host, timeout=10)
    try:
        connection.request("GET", path, headers={"Accept": "application/pdf", "User-Agent": "GovAPI-Core/1"})
        response = connection.getresponse()
        if response.status != 200 or response.headers.get_content_type() != "application/pdf":
            raise SubmissionStatusError(f"The {label} decision could not be read.")
        raw = response.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise SubmissionStatusError(f"The {label} decision exceeded the read limit.")
        return raw
    except (HTTPException, OSError):
        raise SubmissionStatusError(f"The {label} decision could not be read.") from None
    finally:
        connection.close()


def read_decision_pages(host, path, label, indices):
    try:
        from pypdf import PdfReader
        from pypdf.errors import PyPdfError
    except ImportError:
        raise SubmissionStatusError("Install pypdf in the Core environment.") from None
    raw = download_decision_pdf(host, path, label)
    if not raw.startswith(b"%PDF-"):
        raise SubmissionStatusError(f"{label} did not return a PDF decision.")
    try:
        pdf = PdfReader(BytesIO(raw), strict=True)
        if pdf.is_encrypted or not 1 <= len(pdf.pages) <= 200:
            raise SubmissionStatusError("The supported decision has 1 to 200 unencrypted pages.")
        count = len(pdf.pages)
        return [pdf.pages[i].extract_text() if -count <= i < count else "" for i in indices]
    except (PyPdfError, ValueError, KeyError, NotImplementedError, OSError, RecursionError):
        raise SubmissionStatusError(f"The {label} decision format could not be read.") from None
