"""Read one domestic insurer's licence class and published annual term from the SVG FSA."""

from contextlib import closing
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
import re
from urllib.parse import urlsplit

from adapters.submission_status import SubmissionStatusError
from public_case_watch import VC_INSURANCE, VC_SOURCE, VC_URL, vc_period


HEADERS = {"general": "Motor & General Insurance Companies", "long-term": "Long Term Insurance Companies"}
TITLE = "List of Insurance Companies, Intermediaries and Pension Fund Plans Operating in St. Vincent and the Grenadines"
NOTICE = ("The Public is hereby informed that the following companies and individuals are licensed with the "
          "Financial Services Authority to conduct insurance business in St. Vincent and the Grenadines for the period ")
LIMIT = 512 * 1024


def selector(reference):
    parts = reference.split("|")
    if (len(parts) != 2 or parts[0] not in HEADERS or not 1 <= len(parts[1]) <= 250
            or not parts[1].isprintable() or " ".join(parts[1].split()) != parts[1]):
        raise ValueError("Select a domestic insurance class and the legal name printed by FSA.")
    return parts


def insurance_binding(reference):
    selector(reference)
    return sha256(f"vc|{reference}".encode()).hexdigest()


def fetch():
    uri = urlsplit(VC_URL)
    try:
        with closing(HTTPSConnection(uri.hostname, timeout=10)) as conn:
            conn.request("GET", uri.path, headers={"Accept": "text/html", "User-Agent": "GovAPI/1.0"})
            with conn.getresponse() as response:
                if response.status != 200 or response.headers.get_content_type() != "text/html":
                    raise SubmissionStatusError("The FSA did not return its insurance licence register.")
                raw = response.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise SubmissionStatusError("The FSA register exceeds the supported size.")
        return raw.decode("utf-8-sig")
    except (OSError, HTTPException, UnicodeError):
        raise SubmissionStatusError("Could not read the official FSA domestic insurance register.") from None


def text(node):
    return " ".join(node.get_text(" ", strip=True).split())


def read_register(page, category, company):
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        raise SubmissionStatusError("Install beautifulsoup4 in the Core environment.") from None
    soup = BeautifulSoup(page, "html.parser")
    try:
        main, = soup.find_all("main")
        blocks = main.find_all(["h2", "table"])
        headings = [(i, text(node)) for i, node in enumerate(blocks) if node.name == "h2"]
        notice, = [(i, label) for i, label in headings if label.startswith(NOTICE)]
        section, = [i for i, label in headings if label == TITLE]
        if notice[0] + 1 != section:
            raise ValueError
        period = re.fullmatch(r"January 1(?:, (\d{4}))? to December 31, (\d{4})\.?", notice[1][len(NOTICE):])
        if not period or (period[1] and period[1] != period[2]):
            raise ValueError
        dates = vc_period(period[2])
        end = next((i for i, _ in headings if i > section), len(blocks))
        table, = [node for node in blocks[section + 1:end]
                  if [text(th) for th in node.select("thead > tr > th")] == [HEADERS[category]]]
        body, = table.find_all("tbody", recursive=False)
        names = []
        for row in body.find_all("tr", recursive=False):
            cell, = row.find_all(["th", "td"], recursive=False)
            if cell.name != "td" or cell.has_attr("rowspan") or cell.has_attr("colspan"):
                raise ValueError
            names.append(text(cell))
        if names.count(company) != 1:
            raise ValueError
    except (KeyError, ValueError):
        raise SubmissionStatusError("No unique matching insurer, class and annual term in the FSA notice.") from None
    return {"state": VC_INSURANCE[category], "source": VC_SOURCE, **dates, "events": []}


class VincentInsurance:
    def status(self, reference):
        category, company = selector(reference)
        return read_register(fetch(), category, company)
