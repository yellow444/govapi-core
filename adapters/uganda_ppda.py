"""Read a dated procurement appeal decision published by Uganda's Appeals Tribunal."""

import re
from urllib.parse import quote, unquote, urlsplit

from adapters.public_decision_pdf import MONTHS, read_decision_pages, signed_date
from adapters.submission_status import SubmissionStatusError
from public_case_watch import UGANDA_APPEAL_STATES


HOST = "www.pat.go.ug"
NUMBER = re.compile(r"([1-9][0-9]{0,3})/(20[0-9]{2})")
PDF_PATH = re.compile(r"/sites/default/files/20[0-9]{2}-(?:0[1-9]|1[0-2])/[^/\\%?#|\x00-\x1f\x7f]{1,225}\.pdf", re.I)
HEADING = re.compile(r"^THE REPUBLIC OF UGANDA PUBLIC PROCUREMENT AND DISPOSAL OF PUBLIC ASSETS "
                     r"APPEALS TRIBUNAL APPLICATION NO\.?\s*(\d+) OF (20\d{2})\b", re.I)
DATE = re.compile(r"\bDated at Kampala,? this (\d{1,2})(?:st|nd|rd|th)? day of "
                  r"(" + "|".join(MONTHS) + r"),? (20\d\d)\b", re.I)
DISPOSITION = re.compile(r"^\s*(?:[A-Z]\.\s*)?DISPOSITION\s*$", re.I | re.M)
FIRST_ORDER = re.compile(r"\s*1\.\s*The Application is (?:hereby )?(struck out|dismissed)\.", re.I)


def document_reference(reference):
    number, _, address = (reference or "").partition("|")
    match = NUMBER.fullmatch(number)
    if len(address) > 2000 or not match or not address.startswith("https://"):
        raise ValueError("Provide the application number/year and official decision PDF URL separated by |.")
    url = urlsplit(address)
    path = unquote(url.path, errors="strict")
    if url.scheme != "https" or url.netloc != HOST or url.query or url.fragment or not PDF_PATH.fullmatch(path):
        raise ValueError("Choose a PDF from the Tribunal's official decision downloads.")
    return number, quote(path, safe="/")


def _result(first, penultimate, last, number):
    heading = HEADING.match(" ".join(first.split()))
    dates = list(DATE.finditer(" ".join(last.split())))
    if not heading or "/".join(heading.groups()) != number or len(dates) != 1:
        raise SubmissionStatusError("The Tribunal decision must match the application and contain one signed date.")
    signature = " ".join(last.split())[dates[0].end():]
    if not re.search(r"\bCHAIRPERSON\b", signature, re.I) or not re.search(r"\bMEMBER\b", signature, re.I):
        raise SubmissionStatusError("The Tribunal signature block could not be confirmed.")
    before_date = re.split(r"\bDated\s+at\s+Kampala\b", last, maxsplit=1, flags=re.I)[0]
    ending = penultimate + "\n" + before_date
    sections = list(DISPOSITION.finditer(ending))
    order = FIRST_ORDER.match(ending[sections[0].end():]) if len(sections) == 1 else None
    state = UGANDA_APPEAL_STATES[order[1].lower() if order else "published"]
    return {"state": state, "decision_date": signed_date(*dates[0].groups()), "events": []}


class UgandaProcurementAppeal:
    def status(self, reference):
        number, path = document_reference(reference)
        parts = read_decision_pages(HOST, path, "PPDA Appeals Tribunal", (0, -2, -1))
        return _result(*parts, number)
