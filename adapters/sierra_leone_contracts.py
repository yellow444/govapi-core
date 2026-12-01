"""Verify one signed contract in Sierra Leone's published NPPA award tables."""
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
import re
from threading import Lock
from time import monotonic

from adapters.public_decision_pdf import signed_date
from adapters.submission_status import SubmissionStatusError
from public_case_watch import SL_SIGNED, SL_SOURCE, SL_URL, sl_signed_on


EDITIONS = {"2021": "SIGNED CONTRACTS 2021", "2022-q1": "SIGNED CONTRACTS DATABASE 2022 1st QUARTER"}
MAX_PAGE = 1024 * 1024
MISSING = "NPPA did not confirm one signed contract for this edition, reference, entity and winner."


def selector(reference):
    parts = reference.split("|")
    if len(parts) != 4 or parts[0] not in EDITIONS:
        raise ValueError("Select the edition, procurement number, procuring entity and winning supplier.")
    if any(not 2 <= len(v) <= 180 or not v.isprintable() or v != " ".join(v.split()) for v in parts[1:]):
        raise ValueError("Use the complete procurement reference and names as printed.")
    return tuple(parts)


def binding(reference, signed_on):
    fields = selector(reference)
    return sha256("|".join(("sl", "nppa", *fields, sl_signed_on(signed_on, fields[0]))).encode()).hexdigest()


def read_contract(raw, reference):
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        raise SubmissionStatusError("Install beautifulsoup4 to read the published NPPA register.") from None
    edition, procurement, entity, winner = selector(reference)
    if not raw or len(raw) > MAX_PAGE:
        raise SubmissionStatusError(MISSING)
    try:
        doc = BeautifulSoup(raw.decode("utf-8-sig"), "html.parser")
        def text(element):
            return " ".join(element.get_text(" ", strip=True).split())

        tables = []
        for table in doc.select("table"):
            heading = table.find_previous(["h2", "h3", "h4"])
            if heading and text(heading) == EDITIONS[edition]:
                tables.append(table)
        table, = tables
        headings, *rows = table.find_all("tr")
        fields = [text(c) for c in headings.find_all(["th", "td"], recursive=False)]
        if len(set(fields)) != len(fields):
            raise ValueError
        entity_label, = (label for label in fields if label in ("ENTITY", "NAME OF ENTITY"))
        positions = [fields.index(k) for k in ("PROCUREMENT NUMBER", entity_label, "WINNER", "CONTRACT SIGNED DATE")]
        results = []
        for row in rows:
            cells = row.find_all("td", recursive=False)
            if len(cells) != len(fields):
                continue
            number, buyer, awarded, when = (text(cells[i]) for i in positions)
            if (number, buyer, awarded) == (procurement, entity, winner):
                results.append(when)
        printed, = results
        value = re.fullmatch(r"([0-9]{1,2}) ([A-Za-z]+) ([0-9]{4})", printed)
        if not value:
            raise ValueError
        return sl_signed_on(signed_date(*value.groups()), edition)
    except (ValueError, KeyError, UnicodeError, RecursionError):
        raise SubmissionStatusError(MISSING) from None


class NppaContract:
    def __init__(self):
        self._lock = Lock()
        self._page = None
        self._expires = 0

    @staticmethod
    def _fetch():
        conn = HTTPSConnection("nppa.gov.sl", timeout=15)
        try:
            conn.request("GET", "/contract-awards/", headers={"Accept": "text/html", "User-Agent": "GovAPI-Core/1"})
            with conn.getresponse() as response:
                if response.status != 200 or response.headers.get_content_type() != "text/html":
                    raise SubmissionStatusError("The published NPPA register is unavailable.")
                raw = response.read(MAX_PAGE + 1)
                if not raw or len(raw) > MAX_PAGE:
                    raise SubmissionStatusError(MISSING)
                return raw
        except (OSError, HTTPException):
            raise SubmissionStatusError("Could not reach NPPA's signed-contract tables.") from None
        finally:
            conn.close()

    def status(self, reference):
        selector(reference)
        # All published awards use the same national page, including across local aliases.
        with self._lock:
            if self._page is None or monotonic() >= self._expires:
                self._page = self._fetch()
                self._expires = monotonic() + 60
            raw = self._page
        return {"state": SL_SIGNED, "contract_signed_on": read_contract(raw, reference), "source": SL_SOURCE,
                "source_url": SL_URL, "retrieval": "live", "environment": "prod", "events": []}
