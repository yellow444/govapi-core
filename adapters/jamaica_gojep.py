"""Read one published contract award notice from Jamaica's GoJEP."""

from datetime import datetime
from http.client import HTTPException, HTTPSConnection
from io import BytesIO
import re

from adapters.submission_status import SubmissionStatusError


HOST = "www.gojep.gov.jm"
BODY_LIMIT = 2 * 1024 * 1024
REFERENCE = re.compile(r"([1-9][0-9]{0,11})\|([A-Za-z0-9][A-Za-z0-9 ./_()-]{0,89})")
AWARD_DATE = re.compile(r"Date:\s*(\d{2}/\d{2}/\d{4})\s*\(dd/mm/yyyy\)", re.ASCII)
STATE = "Contract award notice published"


def _result(lines, expected_tender):
    if (lines.count("Contract Award Notice") != 1 or lines.count("Tender Reference Number:") != 1
            or lines.count("Contract award date") != 1):
        raise SubmissionStatusError("The notice has missing or ambiguous award fields.")
    try:
        tender = lines[lines.index("Tender Reference Number:") + 1]
        date = AWARD_DATE.fullmatch(lines[lines.index("Contract award date") + 1])
        if tender != expected_tender or not date:
            raise ValueError
        decision_date = datetime.strptime(date[1], "%d/%m/%Y").date().isoformat()
    except (ValueError, IndexError):
        raise SubmissionStatusError("The notice does not match the tender and award date.") from None
    return {"state": STATE, "decision_date": decision_date, "events": []}


class JamaicaContractAward:
    def status(self, reference):
        match = REFERENCE.fullmatch(reference or "")
        if not match:
            raise ValueError("Provide the notice resource ID and tender reference separated by |.")
        try:
            from pypdf import PdfReader
            from pypdf.errors import PyPdfError
        except ImportError:
            raise SubmissionStatusError("Install the GoJEP PDF dependency in the Core environment.") from None
        connection = HTTPSConnection(HOST, timeout=12)
        try:
            path = ("/epps/notices/downloadNoticeForES.do?resourceId=" + match[1]
                    + "&noticeType=prompt.f306.contract&lang=EN")
            connection.request("GET", path, headers={"Accept": "application/pdf", "User-Agent": "GovAPI-Core/1"})
            response = connection.getresponse()
            if response.status != 200 or response.headers.get_content_type() != "application/pdf":
                raise SubmissionStatusError("GoJEP did not return a public award notice PDF.")
            raw = response.read(BODY_LIMIT + 1)
        except (OSError, HTTPException):
            raise SubmissionStatusError("The GoJEP notice could not be read.") from None
        finally:
            connection.close()
        if not raw.startswith(b"%PDF-") or len(raw) > BODY_LIMIT:
            raise SubmissionStatusError("The GoJEP document is outside the supported PDF format or size.")
        try:
            pdf = PdfReader(BytesIO(raw), strict=True)
            if pdf.is_encrypted or not 1 <= len(pdf.pages) <= 10:
                raise SubmissionStatusError("The GoJEP award notice must have 1 to 10 unencrypted pages.")
            lines = [line.strip() for page in pdf.pages for line in page.extract_text().splitlines() if line.strip()]
        except (PyPdfError, ValueError, KeyError, NotImplementedError, OSError, RecursionError):
            raise SubmissionStatusError("The GoJEP PDF layout could not be read.") from None
        return _result(lines, match[2])
