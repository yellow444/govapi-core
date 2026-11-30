"""Read a party-filed complaint from the Andorran Ombudsman's annual reports."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
import unicodedata

from adapters.submission_status import SubmissionStatusError
from public_case_watch import AD_SOURCE, AD_STATES


# Inclusive PDF page numbers for the six-column dossier tables, including carryovers.
ANNEX = {2022: (147, 33, 49), 2023: (100, 32, 51)}
SOURCE_URL = "https://www.raonadordelciutada.ad/wp-content/uploads/2024/09/Informe-anual-{}.pdf"
DISPOSITIONS = {
    "EN TRÀMIT": "pending",
    "ACORD RESOLUCIÓ FAVORABLE AL DEMANDANT": "complainant",
    "ACORD RESOLUCIÓ FAVORABLE A L'ADMINISTRACIÓ": "administration",
}
INVALID = "Could not match this party-filed complaint to a supported outcome in the selected report."
LIMIT = 16 * 1024 * 1024


def selector(reference):
    parts = reference.split("|")
    if len(parts) not in (2, 3) or not re.fullmatch(r"[1-9][0-9]{0,4}/[0-9]{2}", parts[0]):
        raise ValueError("Select the assigned dossier number and one or two annual report editions.")
    editions = []
    for spec in parts[1:]:
        match = re.fullmatch(r"(2022|2023):([a-f0-9]{64})", spec)
        if not match:
            raise ValueError("Select the report year and SHA-256 of the Ombudsman's original PDF.")
        year = int(match[1])
        if int(parts[0][-2:]) > year % 100 or editions and year <= editions[-1][0]:
            raise ValueError("Select distinct report years in order, starting with or after the filing year.")
        editions.append((year, match[2]))
    return parts[0], editions


def binding(reference):
    dossier, _ = selector(reference)
    return sha256(("ad|raonador|" + dossier).encode()).hexdigest()


def normalized(value):
    return " ".join(unicodedata.normalize("NFC", value or "").replace("’", "'").split())


def complaint_rows(tables):
    rows = {}
    for table in tables:
        for row in table:
            if len(row) != 6 or not re.fullmatch(r"[1-9][0-9]{0,4}/[0-9]{2}", normalized(row[0])):
                continue
            dossier, kind, origin, body, _, disposition = map(normalized, row)
            entry = (body, DISPOSITIONS.get(disposition)) if kind == "QUEIXA" and origin == "INSTÀNCIA DE PART" and body else None
            # A second row for the same number is ambiguous, including an informational row.
            rows[dossier] = None if dossier in rows else entry
    return rows


def read_annex(raw, year, dossier):
    try:
        import pdfplumber
        from pdfminer.psexceptions import PSException
        from pdfplumber.utils.exceptions import PdfminerException
        from pypdf import PdfReader
        from pypdf.errors import PyPdfError
    except ImportError:
        raise SubmissionStatusError("Install pdfplumber and pypdf in the Core environment to read the case tables.") from None
    try:
        with pdfplumber.open(BytesIO(raw)) as document:
            length, first, last = ANNEX[year]
            if (len(document.pages) != length
                    or normalized(document.pages[0].extract_text()) != f"Informe anual al Consell General {year}"):
                raise SubmissionStatusError(INVALID)
            # Use page text only to locate candidates. Table cells supply all evidence.
            search = re.compile(r"(?<![\d/])" + re.escape(dossier) + r"(?![\d/])")
            text = PdfReader(BytesIO(raw))
            pages = (index for index in range(first - 1, last) if search.search(text.pages[index].extract_text()))
            tables = (table for index in pages for table in document.pages[index].extract_tables())
            return complaint_rows(tables).get(dossier)
    except (PdfminerException, PSException, PyPdfError, ValueError, UnicodeError, OSError, IndexError, KeyError, TypeError):
        raise SubmissionStatusError(INVALID) from None


class ComplaintReports:
    def __init__(self, directory):
        self.directory = Path(directory).resolve()
        if self.directory.is_relative_to(Path(__file__).resolve().parents[1]) or not self.directory.is_dir():
            raise ValueError("Set GOVAPI_AD_REPORT_DIR to an existing private directory outside Core.")
        self.editions = {}

    def _complaint(self, year, digest, dossier):
        path = (self.directory / f"report-{year}.pdf").resolve()
        if path.parent != self.directory:
            raise SubmissionStatusError("The selected report must remain in the configured directory.")
        try:
            with path.open("rb") as stream:
                data = stream.read(LIMIT + 1)
        except OSError:
            raise SubmissionStatusError("The selected annual report is unavailable.") from None
        if len(data) > LIMIT or not data.startswith(b"%PDF-") or sha256(data).hexdigest() != digest:
            raise SubmissionStatusError("The saved Ombudsman report differs from the pinned PDF.")
        key = (year, dossier)
        cached = self.editions.get(key)
        if cached is None or cached[0] != digest:
            cached = (digest, read_annex(data, year, dossier))
            self.editions[key] = cached
        return cached[1]

    def status(self, reference):
        dossier, editions = selector(reference)
        history = []
        authority = None
        for year, digest in editions:
            entry = self._complaint(year, digest, dossier)
            if not entry or not entry[1] or authority is not None and entry[0] != authority:
                raise SubmissionStatusError(INVALID)
            authority, outcome = entry
            history.append({"report_year": year, "status": AD_STATES[outcome]})
        return {"state": history[-1]["status"], "report_year": year, "published_history": history,
                "source": AD_SOURCE, "source_url": SOURCE_URL.format(year), "retrieval": "operator-saved", "events": []}
