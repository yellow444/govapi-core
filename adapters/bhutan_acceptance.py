"""Read one Ministry-published e-GP letter accepting a supplier's bid."""

from datetime import datetime
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re

from adapters.public_decision_pdf import download_decision_pdf, LIMIT
from adapters.submission_status import SubmissionStatusError
from public_case_watch import BHUTAN_ACCEPTED, BHUTAN_SOURCE


HOST = "www.moit.gov.bt"
PUBLICATION = re.compile(r"20[0-9]{2}/(?:0[1-9]|1[0-2])/[A-Za-z0-9][A-Za-z0-9._-]{0,120}\.pdf")
HEADING = "Letter of Acceptance (LOA) of Tender/Proposal ID : "
AUTHORITY = "Name of Agency : [Department of Surface Transport]"
OPERATIVE = "as corrected and modified in accordance with the Instructions to Bidders is hereby accepted by our Agency."
FAIL = "The letter does not identify one bid accepted by the Department for this supplier and contract."


def binding(reference):
    return sha256(f"bt|{reference}".encode()).hexdigest()


def acceptance(pages, tender, contract, supplier):
    lines = [" ".join(line.split()) for line in pages[0].splitlines() if line.strip()]
    full = " ".join(" ".join(pages).split())
    if any(full.count(label) != 1 for label in (HEADING, "Contract No:", "Name of Agency :", OPERATIVE)):
        raise SubmissionStatusError(FAIL)
    start = next((i for i, line in enumerate(lines) if line.startswith(HEADING)), -1)
    if start < 0 or len(lines) <= start + 4 or not re.fullmatch(
            re.escape(HEADING + tender) + r"(?: Save As PDF Print Go Back To Dashboard)?", lines[start]):
        raise SubmissionStatusError(FAIL)
    dates = re.fullmatch(r"Contract No: " + re.escape(contract) + r" Date: ([0-9]{2}-[A-Za-z]{3}-[0-9]{4})", lines[start + 1])
    if (not dates or lines[start + 2:start + 4] != ["To", "Name : " + supplier]
            or not lines[start + 4].startswith("Address : ") or AUTHORITY not in lines):
        raise SubmissionStatusError(FAIL)
    letter = " ".join(lines[start + 4:lines.index(AUTHORITY)])
    operative = re.search(r"This is to notify you that your Bid dated ([0-9]{2}-[A-Za-z]{3}-[0-9]{4}) "
                          + r"for the execution of the Works .+? " + re.escape(OPERATIVE)
                          + r" You are hereby instructed to complete the following process within [0-9]+ days "
                          + re.escape("(a) confirm your acceptance of this Letter of Acceptance;"), letter)
    if not operative or letter.count("This is to notify you that your Bid dated") != 1:
        raise SubmissionStatusError(FAIL)
    try:
        issued = datetime.strptime(dates[1], "%d-%b-%Y").date()
        bid = datetime.strptime(operative[1], "%d-%b-%Y").date()
    except ValueError:
        raise SubmissionStatusError(FAIL) from None
    if issued < bid:
        raise SubmissionStatusError(FAIL)
    return {"state": BHUTAN_ACCEPTED, "source": BHUTAN_SOURCE, "decision_date": issued.isoformat(), "events": []}


class BhutanAcceptance:
    def __init__(self, directory=None):
        self.directory = None
        if directory is not None:
            path = Path(directory).expanduser()
            root = path.resolve()
            if not path.is_absolute() or not root.is_dir() or any((p / ".git").exists() for p in (root, *root.parents)):
                raise ValueError("Use an absolute letter directory outside Git.")
            self.directory = root

    def status(self, reference):
        parts = reference.split("|")
        if len(parts) != 5:
            raise ValueError("Select the Ministry publication, SHA-256, tender ID, contract number and exact supplier.")
        publication, digest, tender, contract, supplier = parts
        if (not PUBLICATION.fullmatch(publication) or not re.fullmatch(r"[0-9a-f]{64}", digest)
                or not re.fullmatch(r"[1-9][0-9]{0,15}", tender)
                or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9./_-]{0,119}", contract)
                or not 1 <= len(supplier) <= 240 or not supplier.isprintable() or " ".join(supplier.split()) != supplier):
            raise ValueError("Choose one Ministry PDF and use the fields as printed on the letter.")
        if self.directory is None:
            raw = download_decision_pdf(HOST, "/wp-content/uploads/" + publication, "Bhutan Ministry")
        else:
            path = self.directory / (digest + ".pdf")
            try:
                if path.resolve() != path:
                    raise ValueError("Keep the selected PDF inside the external letter directory.")
                with path.open("rb") as document:
                    raw = document.read(LIMIT + 1)
            except OSError:
                raise SubmissionStatusError("The selected Ministry letter could not be read.") from None
        if len(raw) > LIMIT or not raw.startswith(b"%PDF-") or sha256(raw).hexdigest() != digest:
            raise SubmissionStatusError("The selected Ministry letter differs from its pinned PDF.")
        try:
            from pypdf import PdfReader
            from pypdf.errors import PyPdfError
        except ImportError:
            raise SubmissionStatusError("Install pypdf in the Core environment to read the Bhutan letter.") from None
        try:
            pdf = PdfReader(BytesIO(raw), strict=True)
            if pdf.is_encrypted or not 1 <= len(pdf.pages) <= 4:
                raise ValueError
            pages = [p.extract_text(extraction_mode="layout") for p in pdf.pages]
        except (PyPdfError, ValueError, TypeError, KeyError, IndexError, OSError, NotImplementedError, RecursionError):
            raise SubmissionStatusError("Expected an unencrypted e-GP letter with one to four readable pages.") from None
        return acceptance(pages, tender, contract, supplier)
