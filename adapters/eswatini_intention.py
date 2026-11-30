"""Read an ENPF notice identifying the best evaluated tenderer for a procurement."""
from datetime import date
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re

from adapters.public_decision_pdf import download_decision_pdf, LIMIT, MONTHS
from adapters.submission_status import SubmissionStatusError
from public_case_watch import SZ_NOTICE, SZ_SOURCE, sz_publication


ISSUER = "Eswatini National Provident Fund"
HEADING = "TENDER NOTICE: INTENTION TO AWARD A CONTRACT"
BEST = "DETAILS OF BEST EVALUATED TENDERER"
OTHER = "DETAILS OF OTHER BIDDERS"
FAIL = "The notice does not identify a unique ENPF tender and best evaluated tenderer matching the local selection."
PUBLICATION = re.compile(r"(?:historical|entity-[1-9][0-9]{0,8})/[A-Za-z0-9](?:[A-Za-z0-9._-]|%20){1,180}\.pdf")


def selector(reference):
    parts = reference.split("|")
    if len(parts) != 5:
        raise ValueError("Choose the ESPPRA notice path, SHA-256, tender number, supplier and first publication date.")
    path, digest, tender, supplier, day = parts
    if (not PUBLICATION.fullmatch(path) or ".." in path or not re.fullmatch(r"[a-f0-9]{64}", digest)
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9/-]{0,99}", tender)
            or not 1 <= len(supplier) <= 180 or not supplier.isprintable() or " ".join(supplier.split()) != supplier):
        raise ValueError("Use the printed tender number and supplier name from a supported ESPPRA PDF.")
    sz_publication(day)
    return parts


def binding(reference):
    selector(reference)
    return sha256(("sz|" + reference).encode()).hexdigest()


def published_notice(text, tender, supplier, expected_day):
    lines = [" ".join(line.split()) for line in text.splitlines() if line.strip()]
    if (not lines or lines[0] != HEADING or lines.count(HEADING) != 1 or lines.count(BEST) != 1
            or lines.count(OTHER) != 1 or lines.index(BEST) >= lines.index(OTHER)):
        raise SubmissionStatusError(FAIL)
    best = lines.index(BEST)
    before, chosen = lines[:best], lines[best + 1:lines.index(OTHER)]

    def field(rows, label):
        values = [row[len(label) + 1:] for row in rows if row.startswith(label + " ")]
        if len(values) != 1:
            raise SubmissionStatusError(FAIL)
        return values[0]

    if (field(before, "TENDER No.") != tender or field(before, "PROCURING ENTITY") != ISSUER
            or field(before, "REQUESTING ENTITY") != ISSUER or field(before, "APPROVAL AUTHORITY") != "Controlling Officer"
            or not chosen or chosen[0] != "NAME OF TENDERER " + supplier or field(chosen, "NAME OF TENDERER") != supplier
            or len(chosen) < 2 or not chosen[1].startswith("NATIONALITY ")
            or "contract award decision for the above-cited tender has been reached" not in " ".join(before)
            or "the above contract award decision does not constitute a contract." not in " ".join(chosen)):
        raise SubmissionStatusError(FAIL)
    labels = [row for row in before if row.startswith("DATE OF FIRST PUBLICATION")]
    if len(labels) != 1:
        raise SubmissionStatusError(FAIL)
    match = re.fullmatch(r"DATE OF FIRST PUBLICATION( OF)? ([0-9]{1,2})(st|nd|rd|th) ([A-Za-z]+) ([0-9]{4})", labels[0])
    n = before.index(labels[0])
    if not match or before[n + 1:n + 2] != (["THIS NOTICE"] if match[1] else ["OF THIS NOTICE"]):
        raise SubmissionStatusError(FAIL)
    try:
        day = int(match[2])
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(day % 10, "th") if day not in (11, 12, 13) else "th"
        if match[3] != suffix:
            raise ValueError
        printed = date(int(match[5]), MONTHS.index(match[4]) + 1, day).isoformat()
    except ValueError:
        raise SubmissionStatusError(FAIL) from None
    if printed != expected_day:
        raise SubmissionStatusError(FAIL)
    return {"state": SZ_NOTICE, "notice_published_on": printed, "source": SZ_SOURCE, "events": []}


class EswatiniIntention:
    def __init__(self, directory=None):
        self.directory = Path(directory).resolve() if directory else None
        if self.directory and (self.directory.is_relative_to(Path(__file__).resolve().parents[1]) or not self.directory.is_dir()):
            raise ValueError("Set GOVAPI_SZ_NOTICE_DIR to an existing private directory outside Core.")

    def status(self, reference):
        path, digest, tender, supplier, day = selector(reference)
        if self.directory is None:
            raw = download_decision_pdf("esppra.co.sz", "/documents/intentions/" + path, "ESPPRA")
        else:
            document = (self.directory / (digest + ".pdf")).resolve()
            if document.parent != self.directory or not document.is_file():
                raise SubmissionStatusError("The selected ESPPRA notice is unavailable in the local directory.")
            try:
                with document.open("rb") as stream:
                    raw = stream.read(LIMIT + 1)
            except OSError:
                raise SubmissionStatusError("The selected ESPPRA notice could not be read.") from None
        if len(raw) > LIMIT or not raw.startswith(b"%PDF-") or sha256(raw).hexdigest() != digest:
            raise SubmissionStatusError("The selected notice differs from its pinned PDF.")
        try:
            from pypdf import PdfReader
            from pypdf.errors import PyPdfError
        except ImportError:
            raise SubmissionStatusError("Install pypdf in Core to read the procurement notice.") from None
        try:
            pdf = PdfReader(BytesIO(raw), strict=True)
            if pdf.is_encrypted or len(pdf.pages) != 1:
                raise ValueError
            text = pdf.pages[0].extract_text(extraction_mode="layout")
            if not text or len(text) > 96000:
                raise ValueError
        except (PyPdfError, ValueError, TypeError, OSError, IndexError, KeyError, NotImplementedError, RecursionError):
            raise SubmissionStatusError("Expected a readable, one-page ENPF intention notice.") from None
        return {**published_notice(text, tender, supplier, day), "retrieval": "operator-saved" if self.directory else "live"}
