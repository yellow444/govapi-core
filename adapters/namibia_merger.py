"""Read one merger notification from the Namibian Competition Commission's public registers."""

from contextlib import closing
from datetime import date
from http.client import HTTPException, HTTPSConnection
import re
from urllib.parse import urljoin

from adapters.submission_status import SubmissionStatusError


HOST = "nacc.com.na"
SOURCE = "Namibian Competition Commission · Mergers and Acquisitions"
LIMIT = 1024 * 1024
REGISTERS = {
    "undetermined": "/mergers-under-investigation",
    "determined": "/determined-mergers-and-acquisitions",
}
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
WEEKDAYS = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()
REFERENCE = re.compile(r"[0-9]{4}(?:JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)[0-9]{4}MER")
HEADERS = ["CASE NO.", "DATE RECEIVED", "DETERMINATION", "ACQUIRING UNDERTAKING", "TARGET UNDERTAKING",
           "TYPE OF MERGER", "ANALYST", "LINK"]
GRANT = re.compile(r"^The Commission resolved to approve without conditions\b", re.I)


def fetch(path):
    try:
        with closing(HTTPSConnection(HOST, timeout=6)) as connection:
            connection.request("GET", path, headers={"Accept": "text/html", "User-Agent": "GovAPI-Core/1"})
            with connection.getresponse() as response:
                if response.status != 200 or response.headers.get_content_type() != "text/html":
                    raise SubmissionStatusError("The Commission's public page is unavailable.")
                raw = response.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise SubmissionStatusError("The register exceeded the read limit.")
        return raw.decode("utf-8-sig")
    except (HTTPException, OSError, UnicodeError):
        raise SubmissionStatusError("The Commission register could not be read.") from None


def one(values):
    if len(values) != 1:
        raise SubmissionStatusError("The Commission record is missing or ambiguous.")
    return values[0]


def text(node):
    return " ".join(node.get_text(" ", strip=True).split())


def register_entries(soup, section, reference):
    table = one(soup.select("table#datatable.mergers"))
    if [text(cell) for cell in table.select("thead th")] != HEADERS:
        raise SubmissionStatusError("Unknown register structure.")
    detail_path = f"/mergers-and-acquisitions/{section}/{reference.lower()}"
    entries = []
    for row in table.select("tbody > tr"):
        cells = row.find_all("td", recursive=False)
        if not cells or text(cells[0]) != reference:
            continue
        if len(cells) != len(HEADERS):
            raise SubmissionStatusError("Incomplete case row.")
        for cell in (cells[0], cells[-1]):
            link = one(cell.select("a[href]"))
            if urljoin(f"https://{HOST}/", link["href"]) != f"https://{HOST}{detail_path}":
                raise SubmissionStatusError("The row points to a different case.")
        entries.append((section, detail_path, text(cells[1]), text(cells[2])))
    return entries


def iso_date(value):
    match = re.fullmatch(r"([A-Za-z]+), ([0-9]{1,2}) ([A-Za-z]{3}) ([0-9]{4})", value)
    if match:
        weekday, day, month, year = match.groups()
        try:
            parsed = date(int(year), MONTHS.index(month) + 1, int(day))
            if WEEKDAYS[parsed.weekday()] == weekday:
                return parsed.isoformat()
        except ValueError:
            pass
    raise SubmissionStatusError("The Commission record has an invalid date.")


def parse_detail(soup, reference, section, received, determined):
    main = one(soup.select("main"))
    if text(one(main.select("h1"))).upper() != f"CASE NO: {reference}":
        raise SubmissionStatusError("The detail heading identifies a different case.")
    table = one(main.select("table.merger-table"))
    for name, expected in (("Date Received:", received), ("Determination:", determined)):
        label = one([cell for cell in table.select("td.strong") if text(cell) == name])
        value = label.find_next_sibling()
        if value is None or value.name != "td" or text(value) != expected:
            raise SubmissionStatusError("The register and its case detail disagree.")

    descriptions = []
    for paragraph in main.select("p"):
        for label in paragraph.find_all(["b", "strong"], recursive=False):
            if text(label).rstrip(":").strip().casefold() == "description of transaction":
                full = text(paragraph)
                if not full.startswith(text(label)):
                    raise SubmissionStatusError("Unexpected transaction description layout.")
                descriptions.append(full[len(text(label)):].lstrip(" :"))
    description = one(descriptions)
    if not description:
        raise SubmissionStatusError("The transaction description is missing.")
    receipt = iso_date(received)
    result = {"received_date": receipt, "source": SOURCE, "events": []}
    if section == "undetermined":
        if determined or re.search(r"\bCommission resolved to\b", description, re.I):
            raise SubmissionStatusError("Conflicting information for a case under investigation.")
        return {**result, "state": "Under investigation"}
    decision = iso_date(determined)
    if decision < receipt or not GRANT.match(description):
        raise SubmissionStatusError("The decision date or operative wording is unsupported.")
    return {**result, "state": "Approved without conditions", "decision_date": decision}


class NamibiaMerger:
    def status(self, reference):
        reference = reference.upper()
        if not REFERENCE.fullmatch(reference):
            raise ValueError("Use the complete NaCC merger case number.")
        try:
            from bs4 import BeautifulSoup
        except ImportError:
            raise SubmissionStatusError("Install beautifulsoup4 in the Core environment.") from None
        matches = []
        for section, path in REGISTERS.items():
            soup = BeautifulSoup(fetch(path), "html.parser")
            matches.extend(register_entries(soup, section, reference))
        section, path, received, determined = one(matches)
        return parse_detail(BeautifulSoup(fetch(path), "html.parser"), reference, section, received, determined)
