"""Read the narrow unconditional-approval format of a locally retained CCA original."""

from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
from unicodedata import normalize

from adapters.public_decision_pdf import LIMIT, MONTHS, signed_date
from adapters.submission_status import SubmissionStatusError
from public_case_watch import BOTSWANA_APPROVAL, BOTSWANA_SOURCE


REFERENCE = re.compile(r"([1-9][0-9]{0,3})/(20[0-9]{2})\|([a-f0-9]{64})\|([^|\r\n]{25,1400})")
NUMBERED = re.compile(r"\bmerger decision no\.?\s*([0-9]{1,4})\s*(?:of\s+|:)\s*(20[0-9]{2})\b")
TITLE = re.compile(r"\bdecision on the assessment of (.+?) introduction of the merging parties\b")
OPERATIVE = re.compile(r"\bpursuant to (?:the provisions? of )?section 53 of the (?:competition )?act,? "
                       r"the authority has (?:decided to unconditionally approve|unconditionally approved) ")
DATELINE = re.compile(r"\bdated at gaborone on this (\d{1,2})(?:st|nd|rd|th)? day of ("
                      + "|".join(MONTHS).lower() + r") (20\d\d)\b")
STATUTORY = ("however, as stated under section 61 of the act, this approval does not override or negate any other "
             "mandatory statutory approvals or processes that any of the parties to this merger must comply with "
             "under the laws of botswana.")


def plain(text):
    return " ".join(normalize("NFKC", text).casefold().split())


def decision_date(pages, number, year, transaction):
    first = plain(pages[0])
    text = plain(" ".join(pages))
    expected = plain(transaction)
    headings = TITLE.findall(first)
    if (NUMBERED.findall(text) != [(number, year)] or not NUMBERED.search(first)
            or len(headings) != 1 or headings[0].rstrip(".") != expected
            or not expected.startswith("the proposed acquisition of ") or " by " not in expected):
        raise SubmissionStatusError("The decision heading does not match the selected transaction.")
    parts = re.split(r"\bthe determination\b", text)
    if len(parts) != 2 or "notice is hereby given on the decision made by the competition and consumer authority" not in first:
        raise SubmissionStatusError("Expected one CCA determination.")
    ending = parts[1]
    orders = list(OPERATIVE.finditer(ending))
    dates = list(DATELINE.finditer(ending))
    if len(orders) != 1 or len(dates) != 1 or orders[0].end() >= dates[0].start():
        raise SubmissionStatusError("The original has no supported dated operative approval.")
    order = ending[orders[0].end():dates[0].start()].strip()
    signature = ending[dates[0].end():]
    if (order not in (expected + ".", expected + ". " + STATUTORY)
            or not re.search(r"\bchief executive officer,? competition and consumer authority\b", signature)):
        raise SubmissionStatusError("The disposition or sign-off differs from the supported CCA decision.")
    return signed_date(*dates[0].groups())


class BotswanaDecision:
    def __init__(self, directory):
        self.directory = Path(directory).expanduser().resolve()
        if not self.directory.is_dir() or any((p / ".git").exists() for p in (self.directory, *self.directory.parents)):
            raise ValueError("Set GOVAPI_BW_CCA_DIR to an existing private directory outside Git.")

    def status(self, reference):
        match = REFERENCE.fullmatch(reference)
        if not match:
            raise ValueError("Configure the decision number, year, file digest and expected transaction.")
        number, year, digest, transaction = match.groups()
        file = self.directory / (digest + ".pdf")
        try:
            if file.resolve() != file:
                raise ValueError("Keep the retained CCA original in the configured directory.")
            with file.open("rb") as handle:
                raw = handle.read(LIMIT + 1)
        except OSError:
            raise SubmissionStatusError("The selected local CCA original could not be opened.") from None
        if len(raw) > LIMIT or not raw.startswith(b"%PDF-") or sha256(raw).hexdigest() != digest:
            raise SubmissionStatusError("The retained decision does not match its configured PDF digest.")
        try:
            from pypdf import PdfReader
            from pypdf.errors import PyPdfError
        except ImportError:
            raise SubmissionStatusError("Install pypdf in the Core environment.") from None
        try:
            pdf = PdfReader(BytesIO(raw), strict=True)
            if pdf.is_encrypted or not 1 <= len(pdf.pages) <= 20:
                raise SubmissionStatusError("Choose a text-readable CCA decision of 1 to 20 pages.")
            pages = [page.extract_text() for page in pdf.pages]
            if any(not page.strip() for page in pages):
                raise SubmissionStatusError("The selected PDF has a page without readable text.")
            date = decision_date(pages, number, year, transaction)
        except (PyPdfError, KeyError, ValueError, OSError, TypeError, RecursionError, NotImplementedError):
            raise SubmissionStatusError("The retained PDF could not be read as a supported decision.") from None
        return {"state": BOTSWANA_APPROVAL, "source": BOTSWANA_SOURCE, "decision_date": date, "events": []}
