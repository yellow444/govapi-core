"""Read a plant-food establishment's issued approval in a dated ONSSA register."""

from contextlib import closing
from datetime import date, datetime
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
from threading import Lock
import unicodedata

from adapters.public_decision_pdf import download_decision_pdf
from adapters.submission_status import SubmissionStatusError
from public_case_watch import ONSSA_APPROVAL, ONSSA_SOURCE, ONSSA_SUSPENDED


HOST = "www.onssa.gov.ma"
PATH = re.compile(r"/wp-content/uploads/20[0-9]{2}/(?:0[1-9]|1[0-2])/(?=[A-Za-z0-9_.-]*agrees)[A-Za-z0-9_-][A-Za-z0-9_.-]{0,149}\.pdf", re.I | re.ASCII)
PERMIT = re.compile(r"[A-Z][A-Z0-9]{0,15}(?:\.[0-9]{1,6}){3}")
LIMIT = 4 * 1024 * 1024
PDFIUM_LOCK = Lock()
MONTHS = "janvier fevrier mars avril mai juin juillet aout septembre octobre novembre decembre".split()
OLD_HEADER = ("direction regionale", "service provincial", "nom de l'etablissement", "adresse", "activite de l'etablissement",
              "numero agrement/autorisation", "date de delivrance", "type", "etat")
NEW_HEADER = (*OLD_HEADER[:2], "province", *OLD_HEADER[2:-1])


def permit_binding(reference, state):
    return sha256(f"ma|{reference}|{state}".encode()).hexdigest()


def words(value):
    return " ".join((value or "").replace("’", "'").split())


def heading(value):
    text = unicodedata.normalize("NFD", words(value).casefold())
    return "".join(c for c in text if not unicodedata.combining(c)).replace("/ ", "/")


def edition_date(lines):
    title, issued = [heading(x).strip("() ") for x in lines[:2]]
    if title == "liste des etablissements et entreprises agrees sur le plan sanitaire":
        m = re.fullmatch(r"situation jusqu'au ([0-9]{2}/[0-9]{2}/[0-9]{4})", issued)
        if m:
            return datetime.strptime(m[1], "%d/%m/%Y").date()
    elif title == "liste des etablissements et entreprises agrees":
        m = re.fullmatch(r"situation du ([0-9]{1,2}) ([a-z]+) (20[0-9]{2})", issued)
        if m and m[2] in MONTHS:
            return date(int(m[3]), MONTHS.index(m[2]) + 1, int(m[1]))
    raise SubmissionStatusError("Choose a dated ONSSA register of approved plant-food establishments.")


def selected_row(header, rows, number, establishment, activity):
    columns = tuple(heading(c) for c in header)
    if columns not in (OLD_HEADER, NEW_HEADER):
        raise SubmissionStatusError("The approval register has an unfamiliar table layout.")
    matches = []
    for row in rows:
        if len(row) != len(columns):
            raise SubmissionStatusError("The selected register page contains a malformed row.")
        values = dict(zip(columns, map(words, row)))
        if values["numero agrement/autorisation"] == number:
            matches.append(values)
    if len(matches) != 1:
        raise SubmissionStatusError("Expected a single table row for this approval.")
    item = matches[0]
    if (item["nom de l'etablissement"] != establishment or item["activite de l'etablissement"] != activity
            or item["type"] != "Agrément" or ("etat" in item and item["etat"] not in ("Délivrée", "Suspendue"))):
        raise SubmissionStatusError("The establishment, activity or reported approval state does not match.")
    state = ONSSA_SUSPENDED if item.get("etat") == "Suspendue" else ONSSA_APPROVAL
    return state, datetime.strptime(item["date de delivrance"], "%d/%m/%Y").date()


def find_page(raw, number, pdfium):
    # PDFium cannot run concurrently in different threads. The number may occur on any page.
    pattern = re.compile(r"(?<![A-Za-z0-9.])" + re.escape(number) + r"(?![A-Za-z0-9.])")
    hits = []
    with PDFIUM_LOCK, pdfium.PdfDocument(raw) as pdf:
        if not 1 <= len(pdf) <= 100:
            raise SubmissionStatusError("The selected document is outside the supported approval register format.")
        for i in range(len(pdf)):
            with closing(pdf[i]) as page:
                with closing(page.get_textpage()) as text:
                    hits.extend([i] * len(pattern.findall(text.get_text_bounded())))
    if len(hits) != 1:
        raise SubmissionStatusError("The selected approval number is absent or repeated in this edition.")
    return hits[0]


def read_original(raw, number, establishment, activity):
    try:
        import pdfplumber
        import pypdfium2 as pdfium
        from pdfminer.pdfexceptions import PDFException
    except ImportError:
        raise SubmissionStatusError("Install pdfplumber in the Core environment.") from None
    try:
        page = find_page(raw, number, pdfium)
        with pdfplumber.open(BytesIO(raw)) as pdf:
            first = pdf.pages[0]
            as_of = edition_date(first.extract_text().splitlines())
            headers = first.extract_tables()
            if len(headers) != 1 or not headers[0]:
                raise SubmissionStatusError("Expected one official approval table.")
            table = headers[0]
            if page:
                selected = pdf.pages[page].extract_tables()
                if len(selected) != 1:
                    raise SubmissionStatusError("Expected one complete table on the selected page.")
                rows = selected[0]
            else:
                rows = table[1:]
            state, issued = selected_row(table[0], rows, number, establishment, activity)
        if issued > as_of:
            raise SubmissionStatusError("The approval issue date is later than the register edition.")
        return {"state": state, "source": ONSSA_SOURCE, "approval_issued_date": issued.isoformat(),
                "register_as_of": as_of.isoformat(), "events": []}
    except (ValueError, TypeError, IndexError, OverflowError, PDFException, pdfium.PdfiumError):
        raise SubmissionStatusError("The selected edition has an unsupported date or document format.") from None


class MoroccoApproval:
    def __init__(self, directory=None):
        self.directory = None
        if directory is not None:
            path = Path(directory).expanduser()
            self.directory = path.resolve()
            if (not path.is_absolute() or not self.directory.is_dir()
                    or any((p / ".git").exists() for p in (self.directory, *self.directory.parents))):
                raise ValueError("Use an absolute private register directory outside Git.")

    def status(self, reference):
        parts = reference.split("|")
        if (len(parts) != 5 or not PATH.fullmatch(parts[0]) or ".." in parts[0] or not re.fullmatch(r"[a-f0-9]{64}", parts[1])
                or not PERMIT.fullmatch(parts[2]) or any(not val.isprintable() or words(val) != val
                    or not 1 <= len(val) <= 600 for val in parts[3:])):
            raise ValueError("Choose the official PDF path, digest, approval number, establishment and activity.")
        path, digest, number, establishment, activity = parts
        if self.directory is None:
            raw = download_decision_pdf(HOST, path, "ONSSA")
        else:
            file = self.directory / (digest + ".pdf")
            if file.resolve() != file:
                raise ValueError("Use a PDF inside the configured private directory.")
            try:
                with file.open("rb") as stream:
                    raw = stream.read(LIMIT + 1)
            except OSError:
                raise SubmissionStatusError("The selected ONSSA original could not be read.") from None
        if not raw.startswith(b"%PDF-") or len(raw) > LIMIT or sha256(raw).hexdigest() != digest:
            raise SubmissionStatusError("The official edition does not match the selected PDF digest.")
        return read_original(raw, number, establishment, activity)
