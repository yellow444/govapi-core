"""Match an invitation and a named supplier in Kiribati's published medium-value awards."""

from contextlib import closing
from datetime import datetime
from decimal import Decimal
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
import re

from adapters.submission_status import SubmissionStatusError
from public_case_watch import KI_AWARD, KI_SOURCE, KI_URL


HOST = "procurement.gov.ki"
AWARDS_PATH = "/-189"
LIMIT = 768 * 1024
YEAR = "2024"
HEADING = "Medium Value Procurement (contract values from $10,000 to $49,999)"
COLUMNS = ("Procuring Entity", "Procurement title/description", "Awardee", "Contract value approved", "Implementation date")
FAIL = "The CPU invitation and published award did not confirm the selected procurement and supplier."


def selector(reference):
    fields = reference.split("|")
    if (len(fields) != 5 or not re.fullmatch(r"[1-9][0-9]{0,6}", fields[0])
            or not re.fullmatch(r"[A-Za-z0-9-]{4,45}-24", fields[1])
            or any(not 1 <= len(field) <= 200 or not field.isprintable()
                   or " ".join(field.split()) != field for field in fields[2:])):
        raise ValueError("Configure the CPU invitation page number, procurement reference, entity, exact title and awardee.")
    return fields


def binding(reference):
    return sha256(("ki|" + reference).encode()).hexdigest()


def read_page(path):
    try:
        with closing(HTTPSConnection(HOST, timeout=12)) as conn:
            conn.request("GET", path, headers={"Accept": "text/html", "User-Agent": "GovAPI Core/1"})
            reply = conn.getresponse()
            if reply.status != 200 or reply.headers.get_content_type() != "text/html":
                raise SubmissionStatusError("The CPU did not return its public procurement page.")
            raw = reply.read(LIMIT + 1)
            if len(raw) > LIMIT:
                raise SubmissionStatusError("The CPU page exceeded the read limit.")
            return raw.decode("utf-8-sig")
    except (OSError, HTTPException, UnicodeError):
        raise SubmissionStatusError("The public CPU page could not be read.") from None


def text(node):
    return " ".join(node.get_text(" ", strip=True).split())


def single(nodes):
    if len(nodes) != 1:
        raise SubmissionStatusError(FAIL)
    return nodes[0]


def read_award(invitation, awards, reference):
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        raise SubmissionStatusError("Install beautifulsoup4 in the Core environment.") from None
    _, number, organization, title, supplier = selector(reference)
    doc = BeautifulSoup(invitation, "html.parser")
    article = single(doc.select("article.node--type-tenders"))
    if (text(single(doc.select("title"))) != number + " | Central Procurement Unit"
            or text(single(article.select(".field--name-body"))) != organization
            or text(single(article.select(".field--name-field-description .field__item"))) != title):
        raise SubmissionStatusError(FAIL)
    moments = []
    for field in ("oop", "closing-date"):
        stamp = single(article.select(f".field--name-field-{field} time")).get("datetime", "")
        try:
            moments.append(datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ"))
        except ValueError:
            raise SubmissionStatusError(FAIL) from None
    if moments[0] > moments[1] or any(str(moment.year) != YEAR for moment in moments):
        raise SubmissionStatusError(FAIL)

    doc = BeautifulSoup(awards, "html.parser")
    if text(single(doc.select("title"))) != "Awarded Contracts | Central Procurement Unit":
        raise SubmissionStatusError(FAIL)
    section = single([h for h in doc.select("article.node--type-page table h4") if text(h) == HEADING])
    table = section.find_parent("table")
    rows = table.select(":scope > tbody > tr")
    if len(rows) != 2 or text(rows[0]) != HEADING + " " + YEAR + " Procurement":
        raise SubmissionStatusError(FAIL)
    cells = rows[1].find_all("td", recursive=False)
    if len(cells) != len(COLUMNS):
        raise SubmissionStatusError(FAIL)
    # This edition stores one paragraph per award inside each column.
    values = [[text(p) for p in cell.find_all("p", recursive=False)] for cell in cells]
    if any(not col or col[0] != header for col, header in zip(values, COLUMNS)):
        raise SubmissionStatusError(FAIL)
    columns = [col[1:] for col in values[:4]]
    if len({len(col) for col in columns}) != 1 or any(not value for col in columns for value in col):
        raise SubmissionStatusError(FAIL)
    match = single([row for row in zip(*columns) if row[:2] == (organization, title)])
    if (match[2] != supplier or supplier.casefold() == "multiple suppliers"
            or not re.fullmatch(r"\$(?:[1-9][0-9]{0,2}(?:,[0-9]{3})+|[1-9][0-9]*)(?:\.[0-9]{2})?", match[3])):
        raise SubmissionStatusError(FAIL)
    amount = Decimal(match[3][1:].replace(",", ""))
    if not Decimal(10000) <= amount < Decimal(50000):
        raise SubmissionStatusError(FAIL)
    return {"state": KI_AWARD, "award_year": YEAR, "approved_value_aud": f"{amount:.2f}", "source": KI_SOURCE,
            "source_url": KI_URL, "retrieval": "live", "events": []}


class ProcurementAward:
    def status(self, reference):
        page = selector(reference)[0]
        return read_award(read_page("/-" + page), read_page(AWARDS_PATH), reference)
