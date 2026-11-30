"""Match a single-supplier award in one selected English GHANEPS notice."""

from datetime import datetime
from decimal import Decimal
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re

from adapters.public_decision_pdf import download_decision_pdf
from adapters.submission_status import SubmissionStatusError
from public_case_watch import GHANA_AWARD, GHANA_SOURCE


LIMIT = 2 * 1024 * 1024
DAY = r"[0-9]{2}/[0-9]{2}/[0-9]{4}"
MONEY = r"[0-9]+(?:\.[0-9]{1,2})?"


def award_binding(reference):
    return sha256(f"gh|{reference}".encode()).hexdigest()


def read_notice(text, reference, entity, title, supplier):
    lines = [" ".join(line.split()) for line in text.splitlines() if line.strip()]
    if (lines[:2] != ["The Government of the Republic of Ghana", entity]
            or lines.count("In reply please quote") != 1):
        raise SubmissionStatusError("The notice does not identify the selected procuring entity.")
    split = lines.index("In reply please quote")
    if lines[split+1:split+4] != [reference, entity, "_____"]:
        raise SubmissionStatusError("The notice does not match the selected tender reference and entity.")
    letter_date = re.fullmatch("Date (" + DAY + ")", lines[split-1])
    body = " ".join(lines[split+4:])
    heading = f"RE: {title} SUB: NOTIFICATION OF CONTRACT AWARD "
    if not body.startswith(heading) or not letter_date:
        raise SubmissionStatusError("The letter must be a dated contract award for the selected tender title.")
    decision = re.fullmatch(
        r"1\. Reference is being made to the bid documents submitted by (" + DAY + r") , for the above captioned matter\. "
        r"2\. Kindly be informed that the " + re.escape(entity) + r" Head of Entity on (" + DAY + r") , "
        r"approved award of the contract to " + re.escape(supplier) + r" For " + re.escape(title)
        + r" at the contract price of GHS (" + MONEY + r") VAT inclusive\. CONGRATULATIONS _____",
        body[len(heading):])
    if not decision:
        raise SubmissionStatusError("The original does not state a single award to the selected supplier for this tender.")
    try:
        due, approved, issued = (datetime.strptime(day, "%d/%m/%Y").date()
                                 for day in (decision[1], decision[2], letter_date[1]))
    except ValueError:
        raise SubmissionStatusError("The contract award notice contains an invalid date.") from None
    if not due <= approved <= issued or Decimal(decision[3]) <= 0:
        raise SubmissionStatusError("The award notice has inconsistent dates or contract price.")
    return {"state": GHANA_AWARD, "source": GHANA_SOURCE, "decision_date": approved.isoformat(), "events": []}


class GhanaAwardNotice:
    def __init__(self, directory=None):
        self.directory = None
        if directory is None:
            return
        path = Path(directory).expanduser()
        self.directory = path.resolve()
        if (not path.is_absolute() or not self.directory.is_dir()
                or any((p / ".git").exists() for p in (self.directory, *self.directory.parents))):
            raise ValueError("Use an absolute notice directory outside Git.")

    def original(self, resource, document, digest):
        if self.directory is None:
            path = f"/epps/cft/downloadNotice.do?resourceId={resource}&lang=en&documentId={document}&noticeType=430"
            return download_decision_pdf("www.ghaneps.gov.gh", path, "GHANEPS")
        path = self.directory / (digest + ".pdf")
        try:
            if path.resolve() != path:
                raise ValueError("Use the selected PDF inside the private notice directory.")
            with path.open("rb") as stream:
                return stream.read(LIMIT + 1)
        except OSError:
            raise SubmissionStatusError("The selected award notice could not be read.") from None

    def status(self, selection):
        parts = selection.split("|")
        if (len(parts) != 6 or not re.fullmatch(r"[1-9][0-9]{0,11}/[1-9][0-9]{0,11}", parts[0])
                or not re.fullmatch(r"[0-9a-f]{64}", parts[1])
                or any(not 1 <= len(field) <= 1200 or not field.isprintable()
                       or " ".join(field.split()) != field for field in parts[2:])):
            raise ValueError("Configure the resource/document IDs, PDF digest, reference, entity, title and supplier.")
        resource, document = parts[0].split("/")
        raw = self.original(resource, document, parts[1])
        if len(raw) > LIMIT or not raw.startswith(b"%PDF-") or sha256(raw).hexdigest() != parts[1]:
            raise SubmissionStatusError("The award notice differs from the selected PDF.")
        try:
            from pypdf import PdfReader
            from pypdf.errors import PyPdfError
        except ImportError:
            raise SubmissionStatusError("Install pypdf in the Core environment.") from None
        try:
            pdf = PdfReader(BytesIO(raw), strict=True)
            if pdf.is_encrypted or len(pdf.pages) != 1:
                raise ValueError
            text = pdf.pages[0].extract_text(extraction_mode="layout")
        except (PyPdfError, ValueError, TypeError, KeyError, IndexError, OSError, NotImplementedError, RecursionError):
            raise SubmissionStatusError("Expected a readable one-page original award notice.") from None
        return read_notice(text, *parts[2:])
