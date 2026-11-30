"""Read a bidder's inadmissible appeal from an operator-retained ARCOP decision."""
from datetime import date
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
import unicodedata

from adapters.public_decision_pdf import LIMIT
from adapters.submission_status import SubmissionStatusError
from public_case_watch import SN_OUTCOME, SN_SOURCE, sn_observation

MONTHS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
FRENCH_DATE = r"([0-9]{1,2}) ([a-zéû]+) ([0-9]{4})"
INVALID = "The PDF does not match the selected ARCOP decision, incoming letter and inadmissible appeal."


def selector(reference):
    parts = reference.split("|")
    if len(parts) != 6:
        raise ValueError("Select the PDF digest, decision number, incoming letter number, bidder and both printed dates.")
    digest, number, incoming, name, filing, decision = parts
    if (not re.fullmatch(r"[a-f0-9]{64}", digest) or not re.fullmatch(r"[0-9]{1,6}", number)
            or not re.fullmatch(r"[0-9][0-9A-Z/-]{0,30}", incoming) or not 1 <= len(name) <= 200
            or not name.isprintable() or name != " ".join(name.split())):
        raise ValueError("Enter the digest, complete numbers and complete bidder name from the selected decision.")
    sn_observation(f"{filing}.{decision}")
    return parts


def binding(reference):
    selector(reference)
    return sha256(("sn|" + reference).encode()).hexdigest()


def printed_day(fields):
    try:
        day, month, year = fields
        return date(int(year), MONTHS.index(month) + 1, int(day)).isoformat()
    except ValueError:
        raise SubmissionStatusError(INVALID) from None


def normalized(text):
    return " ".join(unicodedata.normalize("NFC", text).replace("’", "'").casefold().split())


def decision_status(pages, number, incoming, name, filing, decision):
    if len(pages) != 3:
        raise SubmissionStatusError(INVALID)
    cover, facts, order = [normalized(page) for page in pages]
    headers = re.findall(r"décision n°\s*([0-9]+)\s*/arcop/crd/def du " + FRENCH_DATE +
                         r" du comité de règlement des différends statuant sur le recours de la (.*?) contestant ", cover)
    letters = re.findall(r"par lettre reçue le " + FRENCH_DATE +
                         r" au service courrier de l'ar\s?cop sous le numéro ([0-9A-Z/-]+), la (.*?) a saisi le comité",
                         facts, re.IGNORECASE)
    if len(headers) != 1 or len(letters) != 1:
        raise SubmissionStatusError(INVALID)
    header, letter = headers[0], letters[0]
    if (header[0] != number or normalized(name) != header[-1] or printed_day(header[1:4]) != decision
            or letter[3].upper() != incoming or letter[-1] != normalized(name) or printed_day(letter[:3]) != filing):
        raise SubmissionStatusError(INVALID)
    pieces = order.split("par ces motifs :")
    if len(pieces) != 2:
        raise SubmissionStatusError(INVALID)
    clauses = re.split(r" (?=[1-9][.)] )", pieces[1].strip())
    if (len(clauses) != 4 or not clauses[0].startswith("1. constate ")
            or not re.fullmatch(r"2[.] (?:en conséquence, )?déclare le recours contentieux irrecevable\s*;", clauses[1])
            or not clauses[2].startswith("3. ordonne la confiscation de la consignation ")
            or not clauses[3].startswith("4. dit ") or "notifier" not in clauses[3]):
        raise SubmissionStatusError(INVALID)
    if re.search(r"\b(recevable|irrecevable|déclare|annule|accueille|rejette)\b", " ".join((clauses[0], clauses[2], clauses[3]))):
        raise SubmissionStatusError(INVALID)
    return {"state": SN_OUTCOME, "source": SN_SOURCE, "filing_received_on": filing,
            "decision_date": decision, "retrieval": "operator-saved", "events": []}


class SenegalProcurementAppeal:
    def __init__(self, directory):
        self.directory = Path(directory).resolve()
        if self.directory.is_relative_to(Path(__file__).resolve().parents[1]) or not self.directory.is_dir():
            raise ValueError("Set GOVAPI_SN_DECISION_DIR to an existing private directory outside Core.")

    def status(self, reference):
        digest, *case = selector(reference)
        path = (self.directory / (digest + ".pdf")).resolve()
        if path.parent != self.directory or not path.is_file():
            raise SubmissionStatusError("The selected ARCOP decision is unavailable in the private directory.")
        try:
            with path.open("rb") as stream:
                data = stream.read(LIMIT + 1)
        except OSError:
            raise SubmissionStatusError("Could not read the selected ARCOP decision.") from None
        if len(data) > LIMIT or not data.startswith(b"%PDF-") or sha256(data).hexdigest() != digest:
            raise SubmissionStatusError("The selected ARCOP decision differs from the pinned original.")
        try:
            from pypdf import PdfReader
            from pypdf.errors import PyPdfError
        except ImportError:
            raise SubmissionStatusError("Install pypdf in the Core environment to read an ARCOP decision.") from None
        try:
            pdf = PdfReader(BytesIO(data), strict=True)
            if pdf.is_encrypted or len(pdf.pages) != 3:
                raise ValueError
            pages = [page.extract_text() for page in pdf.pages]
            if any(not text or len(text) > 96000 for text in pages):
                raise ValueError
        except (PyPdfError, ValueError, UnicodeError, TypeError, OSError, IndexError, KeyError, NotImplementedError, RecursionError):
            raise SubmissionStatusError(INVALID) from None
        return decision_status(pages, *case)
