"""Read a published Nauru Presidential consent to transfer land."""

import re

from adapters.public_decision_pdf import read_decision_pages, signed_date
from adapters.submission_status import SubmissionStatusError


HOST = "www.nauru.gov.nr"
SOURCE = "Republic of Nauru Government Gazette"
ISSUES = {
    "77/2022": ("/media/153379/gazette_77-22.pdf", (0, 1, 2)),
    "145/2021": ("/media/150229/gazette_145-21.pdf", (0, 1, 2)),
}
DAY = r"([1-9][0-9]?)(?:st|nd|rd|th) ([A-Za-z]+),? ([0-9]{4})"
NOTICE = re.compile(r"G\.\s*N\.\s*No\.\s*[1-9][0-9]*/[0-9]{4}", re.I)
REFERENCE = re.compile(r"Cabinet Submission No\.\s*([1-9][0-9]*/[0-9]{4})\b", re.I)
CONSENT = re.compile(
    r"LAND TRANSFER As according to Cabinet Submission No\.\s*[1-9][0-9]*/[0-9]{4}"
    r"\s*[-–—]\s*consent for Transfer of Land Ownership .{1,650}?"
    r" was considered and approval has been granted on [A-Za-z]+,?\s+" + DAY
    + r" for the transfer\b",
    re.I,
)
FAIL = "The Gazette did not confirm one Presidential consent for the selected Cabinet submission."


def selector(reference):
    parts = reference.split("|")
    if len(parts) != 2 or parts[0] not in ISSUES or not re.fullmatch(r"[1-9][0-9]{0,8}/[0-9]{4}", parts[1]):
        raise ValueError("Select a supported Gazette issue and the printed Cabinet submission number.")
    return parts


def find_consent(pages, issue, reference):
    pages = [" ".join((page or "").split()) for page in pages]
    number, _, year = issue.partition("/")
    header = re.search(r"GOVERNMENT GAZETTE PUBLISHED BY AUTHORITY -+\s+No\.\s+" + number + r"\s+" + DAY + r"\s+Nauru\b", pages[0], re.I)
    if not header or header[3] != year:
        raise SubmissionStatusError(FAIL)
    publication = signed_date(*header.groups())
    records = [
        (page_number, notice)
        for page_number, page in zip(ISSUES[issue][1], pages, strict=True)
        for notice in NOTICE.split(page)[1:]
        if reference in REFERENCE.findall(notice)
    ]
    if len(records) != 1:
        raise SubmissionStatusError(FAIL)
    page_number, notice = records[0]
    consent = CONSENT.match(notice.lstrip())
    if not consent or len(REFERENCE.findall(notice)) != 1 or not re.search(r"\bPRESIDENT\b", notice[consent.end():]):
        raise SubmissionStatusError(FAIL)
    decision = signed_date(*consent.groups())
    if decision > publication:
        raise SubmissionStatusError(FAIL)
    return page_number, decision, publication


class NauruLandConsent:
    def status(self, reference):
        issue, submission = selector(reference)
        path, indices = ISSUES[issue]
        pages = read_decision_pages(HOST, path, SOURCE, indices)
        page, decision, publication = find_consent(pages, issue, submission)
        return {
            "state": "Presidential consent for land transfer published",
            "source": SOURCE,
            "source_url": f"https://{HOST}{path}#page={page + 1}",
            "decision_date": decision,
            "publication_date": publication,
            "retrieval": "live",
            "events": [],
        }
