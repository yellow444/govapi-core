"""Read the signed date and, when explicit, disposition of one public review request."""

import re

from adapters.public_decision_pdf import MONTHS, read_decision_pages, signed_date
from adapters.submission_status import SubmissionStatusError
from public_case_watch import KENYA_REVIEW_STATES


HOST = "ppra.go.ke"
REFERENCE = re.compile(r"([1-9][0-9]{0,7})\|([1-9][0-9]{0,3})/(20[0-9]{2})")
CASE = re.compile(r"^(?:1 )?REPUBLIC OF KENYA PUBLIC PROCUREMENT ADMINISTRATIVE REVIEW BOARD "
                  r"APPLICATION NO\.?\s*(\d+)\s*(?:/|OF)\s*(20\d\d)\b", re.I)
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
    orders = FIRST_ORDER.findall(last[:dates[0].start()])
    key = orders[0].lower() if len(orders) == 1 else "published"
    return {"state": KENYA_REVIEW_STATES[key], "decision_date": signed_date(*dates[0].groups()), "events": []}


class KenyaProcurementReview:
    def status(self, reference):
        match = REFERENCE.fullmatch(reference or "")
        if not match:
            raise ValueError("Use the numeric PPRA document ID and the application number/year separated by |.")
        first, last = read_decision_pages(HOST, "/?mdocs-file=" + match[1], "PPRA", (0, -1))
        return _result(first, last, match[2], match[3])
