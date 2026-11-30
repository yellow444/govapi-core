"""Read a dated corporate trustee licence change from one saved FMA quarterly report."""

from datetime import date
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re

from adapters.submission_status import SubmissionStatusError
from public_case_watch import LI_SOURCE, LI_TRUST, li_trust_observation


LIMIT = 2 * 1024 * 1024
FAIL = "No unique matching trust company change in the selected FMA quarterly report."
OUTCOMES = {
    ("Erteilte", "Eingeschränkt erteilt"): "restricted",
    ("Erteilte", "Vollumfänglich erteilt"): "full",
    ("Erloschene", "Zurückgegeben"): "returned",
}
MONTHS = ("Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember")


def selector(reference):
    parts = reference.split("|")
    if len(parts) != 4:
        raise ValueError("Select the PDF digest, quarter end, exact trust company name and change date.")
    digest, edition, name, day = parts
    li_trust_observation(f"full.{day}.{edition}")
    if (not re.fullmatch(r"[0-9a-f]{64}", digest) or not 1 <= len(name) <= 220
            or not name.isprintable() or " ".join(name.split()) != name):
        raise ValueError("Choose the exact FMA edition and printed company name.")
    return parts


def binding(reference):
    selector(reference)
    return sha256(f"li|{reference}".encode()).hexdigest()


def trust_change(pages, fields):
    _, edition, name, day = fields
    report = date.fromisoformat(edition)
    start = report.replace(month=report.month - 2, day=1)
    suffix = f" Bewilligungen vom {start:%d.%m.%Y} bis {report:%d.%m.%Y}"
    as_of = f"Stand: {report.day}. {MONTHS[report.month-1]} {report.year}"
    headers = "Kategorie Finanzintermediär Datum Bemerkungen"
    expected_day = date.fromisoformat(day).strftime("%d.%m.%Y")
    section = None
    seen = set()
    matches = []
    for page in pages:
        lines = [line for line in page.splitlines() if line.strip()]
        normalized = [" ".join(line.split()) for line in lines]
        heading = [row for row in normalized if row.startswith(("Erteilte Bewilligungen vom ", "Erloschene Bewilligungen vom "))]
        stamps = [row for row in normalized if row.startswith("Stand:")]
        if stamps or heading or any(row.startswith(("Neue ", "Neu registrierte ", "Erloschene ")) for row in normalized):
            section = None
        if heading:
            if (len(heading) != 1 or heading[0] not in ("Erteilte" + suffix, "Erloschene" + suffix)
                    or stamps != [as_of] or normalized.count(headers) != 1 or heading[0] in seen):
                raise SubmissionStatusError(FAIL)
            seen.add(heading[0])
            section = heading[0].split()[0]
        if section is None:
            continue
        if "www.fma-li.li" not in page:
            raise SubmissionStatusError(FAIL)
        for i, line in enumerate(lines):
            cells = re.split(r" {2,}", line.strip())
            if len(cells) != 4 or cells[:2] != ["Treuhandgesellschaften", name] or cells[2] != expected_day:
                continue
            state = OUTCOMES.get((section, cells[3]))
            # Only a one-line company name and a separate law citation in the remarks column are supported.
            if (state is None or i + 1 >= len(lines) or lines[i+1].strip() != "(nach TrHG)"
                    or abs(lines[i+1].index("(") - line.index(cells[3])) > 3):
                raise SubmissionStatusError(FAIL)
            matches.append(state)
    if len(matches) != 1:
        raise SubmissionStatusError(FAIL)
    return {"state": LI_TRUST[matches[0]], "licence_change_date": day, "report_as_of": edition,
            "source": LI_SOURCE, "retrieval": "operator-saved", "events": []}


class FmaTrustLicence:
    def __init__(self, directory):
        self.directory = Path(directory).resolve()
        if self.directory.is_relative_to(Path(__file__).resolve().parents[1]) or not self.directory.is_dir():
            raise ValueError("Set GOVAPI_LI_FMA_DIR to an existing private directory outside Core.")

    def status(self, reference):
        fields = selector(reference)
        try:
            from pypdf import PdfReader
            from pypdf.errors import PyPdfError
        except ImportError:
            raise SubmissionStatusError("Install pypdf in the Core environment.") from None
        try:
            path = (self.directory / f"{fields[0]}.pdf").resolve()
            if path.parent != self.directory or not path.is_file():
                raise ValueError
            with path.open("rb") as stream:
                raw = stream.read(LIMIT + 1)
            if (len(raw) > LIMIT or not raw.startswith(b"%PDF-") or sha256(raw).hexdigest() != fields[0]):
                raise ValueError
            pdf = PdfReader(BytesIO(raw), strict=True)
            if pdf.is_encrypted or not 1 <= len(pdf.pages) <= 24:
                raise ValueError
            pages = []
            for page in pdf.pages:
                layout = page.extract_text(extraction_mode="layout")
                if len(layout) > 96_000:
                    raise ValueError
                pages.append(layout)
        except (ValueError, OSError, KeyError, IndexError, TypeError, OverflowError, RecursionError, PyPdfError):
            raise SubmissionStatusError("The pinned FMA report could not be read as a supported PDF.") from None
        return trust_change(pages, fields)
