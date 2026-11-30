"""Read one supervised institution from an identified Central Bank of The Bahamas edition."""

from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re

from adapters.submission_status import SubmissionStatusError
from public_case_watch import BS_EDITION, BS_SOURCE, BS_STATES


# The dated landing page identifies this whole public document. The PDF does not print its as-of date.
EDITION_SHA256 = "cfb7a8bf6ae9e7cd759a846c777d443d34c27398c06b1329b7607e903e4a81e1"
MAX_BYTES = 2 * 1024 * 1024
SECTIONS = {
    "credit-union": (12, "FCU", "Co-Operative Credit Unions"),
    "electronic-money": (13, "PSP", "Electronic Money Service Providers"),
}
FAIL = "The selected master code and institution do not match one row in the chosen Central Bank section."


def selector(reference):
    fields = reference.split("|")
    if len(fields) != 3 or fields[0] not in SECTIONS:
        raise ValueError("Choose the register section, master code and exact institution name.")
    section, code, name = fields
    if (not re.fullmatch(SECTIONS[section][1] + r"[0-9]{4}", code) or not 1 <= len(name) <= 250
            or not name.isprintable() or name != " ".join(name.split())):
        raise ValueError("Choose one exact master code and institution name from the same section.")
    return section, code, name


def binding(reference):
    selector(reference)
    return sha256(f"bs|{reference}".encode()).hexdigest()


def read_section(text, section, code, name):
    number, prefix, title = SECTIONS[section]
    lines = [line for line in text.splitlines() if line.strip()]
    headings = ["CENTRAL BANK OF THE BAHAMAS", "Supervised Financial Institutions", title]
    if section == "electronic-money":
        headings.append("Service Provider")
    first = len(headings)
    if (len(lines) < first + 4 or [line.strip() for line in lines[:first]] != headings
            or " ".join(lines[first].split()) != "Master Code Name PO Box Telephone"
            or not lines[-2].strip().startswith(f"Page {number} ")
            or lines[-1].strip() != "version of this document"):
        raise SubmissionStatusError(FAIL)
    name_start = lines[first].index("Name")
    name_end = lines[first].index("PO Box")
    phone_start = lines[first].index("Telephone")
    rows = []
    for line in lines[first + 1:-2]:
        key = line[:name_start].strip()
        value = line[name_start:name_end].strip()
        if key:
            if (not re.fullmatch(prefix + r"[0-9]{4}", key) or not value or not line[name_end:phone_start].strip()
                    or not line[phone_start:].strip()):
                raise SubmissionStatusError(FAIL)
            rows.append([key, value])
        elif rows and value and not line[name_end:].strip():
            rows[-1][1] += " " + value
        else:
            raise SubmissionStatusError(FAIL)
    matches = [value for key, value in rows if key == code]
    if len(matches) != 1:
        raise SubmissionStatusError(FAIL)
    actual = matches[0]
    state = section
    if section == "credit-union" and actual.endswith(" [In Liquidation]"):
        actual = actual.removesuffix(" [In Liquidation]")
        state = "credit-union-in-liquidation"
    if actual != name:
        raise SubmissionStatusError(FAIL)
    return {"state": BS_STATES[state], "source": BS_SOURCE, "register_as_of": BS_EDITION,
            "retrieval": "operator-saved", "events": []}


class BahamasSupervisedInstitution:
    def __init__(self, filename):
        self.path = Path(filename).resolve()
        if self.path.is_relative_to(Path(__file__).resolve().parents[1]):
            raise ValueError("Set GOVAPI_BS_REGISTER_FILE to the regulator's original PDF outside Core.")

    def status(self, reference):
        section, code, name = selector(reference)
        try:
            with self.path.open("rb") as source:
                raw = source.read(MAX_BYTES + 1)
        except OSError:
            raise SubmissionStatusError("The selected Central Bank register is unavailable.") from None
        if len(raw) > MAX_BYTES or not raw.startswith(b"%PDF-") or sha256(raw).hexdigest() != EDITION_SHA256:
            raise SubmissionStatusError("Expected the October 23, 2026 PDF linked by the Central Bank.")
        try:
            from pypdf import PdfReader
            from pypdf.errors import PyPdfError
        except ImportError:
            raise SubmissionStatusError("Install pypdf in Core to read the Central Bank register.") from None
        try:
            doc = PdfReader(BytesIO(raw), strict=True)
            if doc.is_encrypted or len(doc.pages) != 19:
                raise ValueError
            text = doc.pages[SECTIONS[section][0] - 1].extract_text(extraction_mode="layout")
        except (PyPdfError, ValueError, TypeError, KeyError, IndexError, OSError, NotImplementedError, RecursionError):
            raise SubmissionStatusError("Expected a readable Central Bank supervised institutions edition.") from None
        return read_section(text, section, code, name)
