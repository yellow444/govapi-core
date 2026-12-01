"""Read a selected supplier's lot from a locally saved Lebanese PPA tender page."""

from datetime import date
from email import policy
from email.parser import BytesParser
from hashlib import sha256
from pathlib import Path
import re

from adapters.submission_status import SubmissionStatusError
from public_case_watch import LB_SOURCE, LB_URL, lb_observation

LIMIT = 16 * 1024 * 1024
MONTHS = "January February March April May June July August September October November December".split()
WEEKDAYS = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()
MISMATCH = "The PPA archive does not establish this purchase, lot and supplier."


def selector(reference):
    parts = reference.split("|")
    if len(parts) != 5:
        raise ValueError("Select the archive SHA-256, tender page number, purchase code, lot number and supplier.")
    digest, page, code, lot, supplier = parts
    if (not re.fullmatch(r"[a-f0-9]{64}", digest) or not re.fullmatch(r"[1-9][0-9]{0,9}", page)
            or not re.fullmatch(r"[1-9][0-9]{0,3}", lot)
            or any(not 1 <= len(field) <= 300 or field != " ".join(field.split()) or not field.isprintable()
                   for field in (code, supplier))):
        raise ValueError("Use the complete purchase code, lot number and supplier printed on the English PPA page.")
    return digest, page, code, lot, supplier


def binding(reference):
    return sha256(("lb|ppa|" + "|".join(selector(reference)[1:])).encode()).hexdigest()


def printed_date(value):
    weekday, day, month, year = value.split()
    parsed = date(int(year), MONTHS.index(month) + 1, int(day))
    if not re.fullmatch(r"[0-9]{4}", year) or parsed.year < 2000 or WEEKDAYS[parsed.weekday()] != weekday:
        raise ValueError
    return parsed.isoformat()


def text(tag):
    return " ".join(tag.get_text(" ", strip=True).split())


def fields(table):
    result = {}
    for row in table.select("tr"):
        if row.find_parent("table") is not table:
            continue
        header, value = row.find("th", recursive=False), row.find("td", recursive=False)
        if header and value:
            key = text(header)
            if key in result:
                raise ValueError
            result[key] = text(value)
    return result


def lot_number(title):
    match = re.match(r"^(?:»\s*)?المجموعة\s*\(([0-9]+)\)(?:\s*[-–:]\s*|$)", text(title))
    if not match:
        raise ValueError
    return match[1]


def published_history(html, code, lot, supplier):
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        raise SubmissionStatusError("Install beautifulsoup4 to read a saved PPA page.") from None
    doc = BeautifulSoup(html, "html.parser")
    tender, = doc.select("#tenderInfo")
    awards, = doc.select("#tenderdeadline")
    contract_panels = doc.select("#offerGuarentee")
    if len(contract_panels) > 1:
        raise ValueError
    table = tender.find("table")
    if not table or fields(table).get("Purchase code") != code:
        raise ValueError
    lots = [lot_number(heading) for heading in tender.select("h2.accordion-header")]
    if lots.count(lot) != 1 or len(lots) != len(set(lots)):
        raise ValueError
    selected = []
    for section in awards.find_all("fieldset"):
        legend = section.find("legend", recursive=False)
        if legend and lot_number(legend) == lot:
            for entry in section.find_all("table", recursive=False):
                row = fields(entry)
                if row.get("Result") == "awarded" and row.get("Awarded supplier") == supplier:
                    selected.append(row)
    award, = selected
    history = [lb_observation("award." + printed_date(award["Award publish date"]))]
    signatures = []
    for entry in contract_panels[0].find_all("table") if contract_panels else ():
        if entry.find_parent("table"):
            continue
        row = fields(entry)
        if row.get("Supplier") != supplier or not row.get("Date Signed"):
            continue
        section = entry.find_parent("fieldset")
        legend = section.find("legend", recursive=False) if section else None
        # A supplier can win several lots. An unlabeled contract identifies a lot only in a single-lot tender.
        if (legend and lot_number(legend) == lot) or (not legend and lots == [lot]):
            signatures.append(printed_date(row["Date Signed"]))
    if len(signatures) == 1:
        history.append(lb_observation("signed." + signatures[0]))
    return history


class LebanonProcurement:
    def __init__(self, directory):
        self.directory = Path(directory).resolve()
        if self.directory.is_relative_to(Path(__file__).resolve().parents[1]) or not self.directory.is_dir():
            raise ValueError("Set GOVAPI_LB_PPA_DIR to a private archive directory outside the Core checkout.")

    def status(self, reference):
        digest, page, code, lot, supplier = selector(reference)
        path = (self.directory / (digest + ".mhtml")).resolve()
        if path.parent != self.directory:
            raise SubmissionStatusError(MISMATCH)
        try:
            with path.open("rb") as stream:
                raw = stream.read(LIMIT + 1)
            if len(raw) > LIMIT or sha256(raw).hexdigest() != digest:
                raise ValueError
            archive = BytesParser(policy=policy.default).parsebytes(raw)
            location = str(archive["Snapshot-Content-Location"] or "")
            if not re.fullmatch(r"https://www\.ppa\.gov\.lb/en/tenders/details/" + page + r"(?:/(?:awards|contracts))?", location):
                raise ValueError
            part, = [p for p in archive.walk() if p.get_content_type() == "text/html"
                     and p.get("Content-Location") == location]
            history = published_history(part.get_payload(decode=True).decode("utf-8-sig"), code, lot, supplier)
        except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError):
            raise SubmissionStatusError(MISMATCH) from None
        return {"state": history[-1]["status"], "published_history": history, "events": [],
                "source": LB_SOURCE, "source_url": LB_URL, "retrieval": "operator-saved", "environment": "prod"}
