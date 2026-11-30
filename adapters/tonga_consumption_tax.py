"""Read one company's CT listing from two public Tonga Revenue publications."""

from datetime import date, datetime
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
import re
import subprocess
from tempfile import TemporaryFile
from urllib.parse import urlsplit
from xml.etree import ElementTree

from adapters.public_decision_pdf import download_decision_pdf
from adapters.public_register_http import fetch_official_html, system_curl
from adapters.submission_status import SubmissionStatusError
from public_case_watch import TONGA_CT_LISTED, TONGA_CT_SOURCE


HOST = "www.revenue.gov.to"
EDITION = "/sites/default/files/inline-files/CT%20registered%20as%20of%2027%205%202025_0.pdf"
EDITION_DAY = date(2025, 5, 27)
EDITION_DIGEST = "58175d2689e480dfddca22fc8e05328728b2bfaef13b944ab7e40a7ba5b9828f"
FILE_PATH = re.compile(r"/sites/default/files/inline-files/(?:[A-Za-z0-9_-]|%20){1,160}\.pdf", re.I)
NO_MATCH = "The publications did not return one exact company CT record with the recognized columns."
ARCHIVE_HEADER = ("TIN", "Name", "Village", "Taxpayer", "Organisation", "Commencement", "Date")
CURRENT_HEADER = ("TIN", "Name", "Island", "Village")


def selection(reference):
    number, sep, name = reference.partition("|")
    if (not sep or not re.fullmatch(r"[0-9]{5,8}", number) or not 1 <= len(name) <= 250
            or name != " ".join(name.split()) or not name.isprintable() or "|" in name):
        raise ValueError("Choose the TIN and exact company name printed in both CT publications.")
    return number, name


def ct_binding(reference):
    selection(reference)
    return sha256(f"to|{reference}".encode()).hexdigest()


def current_path():
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        raise SubmissionStatusError("Install beautifulsoup4 in the Core environment.") from None

    limit = 512 * 1024
    if curl := system_curl():
        raw = fetch_official_html(curl, f"https://{HOST}/", limit, "Tonga Revenue")
    else:
        connection = HTTPSConnection(HOST, timeout=12)
        try:
            connection.request("GET", "/", headers={"Accept": "text/html", "User-Agent": "GovAPI-Core/1"})
            response = connection.getresponse()
            if response.status != 200 or response.headers.get_content_type() != "text/html":
                raise SubmissionStatusError("The Revenue homepage is unavailable.")
            raw = response.read(limit + 1)
        except (OSError, HTTPException):
            raise SubmissionStatusError("The Revenue homepage could not be read.") from None
        finally:
            connection.close()
    if len(raw) > limit:
        raise SubmissionStatusError("The Revenue homepage exceeded the read limit.")
    anchors = BeautifulSoup(raw, "html.parser").find_all("a", href=True)
    links = {a["href"] for a in anchors if a.get_text(" ", strip=True) == "CT Registration"}
    if len(links) != 1:
        raise SubmissionStatusError("Expected one CT Registration publication on the Revenue homepage.")
    link = urlsplit(links.pop())
    if (link.scheme or link.netloc) and (link.scheme, link.netloc) != ("https", HOST):
        raise SubmissionStatusError("The CT publication link does not belong to Tonga Revenue.")
    if link.query or link.fragment or not FILE_PATH.fullmatch(link.path) or link.path == EDITION:
        raise SubmissionStatusError("The linked CT register has an unfamiliar publication path.")
    return link.path


def pages(raw):
    if not raw.startswith(b"%PDF-") or len(raw) > 4 * 1024 * 1024:
        raise SubmissionStatusError(NO_MATCH)
    try:
        with TemporaryFile() as out:
            result = subprocess.run(["pdftotext", "-bbox", "-enc", "UTF-8", "-", "-"], input=raw,
                                    stdout=out, stderr=subprocess.DEVNULL, timeout=15, check=False)
            if result.returncode or not 0 < out.tell() <= 4 * 1024 * 1024:
                raise SubmissionStatusError(NO_MATCH)
            out.seek(0)
            root = ElementTree.parse(out)
    except FileNotFoundError:
        raise SubmissionStatusError("Install Poppler's pdftotext in the Core environment.") from None
    except (OSError, subprocess.TimeoutExpired, ElementTree.ParseError):
        raise SubmissionStatusError(NO_MATCH) from None
    parsed = root.findall(".//{*}page")
    if not 1 <= len(parsed) <= 100:
        raise SubmissionStatusError(NO_MATCH)
    return parsed


def selected_cells(raw, number, fields):
    columns = None
    matches = []
    for index, page in enumerate(pages(raw)):
        words = [(float(w.attrib["xMin"]), float(w.attrib["yMin"]), w.text or "") for w in page.findall("{*}word")]
        if index == 0:
            header_rows = []
            for _, y, text in words:
                if text == "TIN":
                    row = sorted((x, value) for x, row_y, value in words if abs(row_y - y) < 1)
                    if tuple(value for _, value in row) == fields:
                        header_rows.append([x for x, _ in row])
            if len(header_rows) != 1:
                raise SubmissionStatusError(NO_MATCH)
            columns = header_rows[0]
            if fields == ARCHIVE_HEADER:
                columns.pop()  # "Commencement Date" is one column.
        ids = sorted((y, text) for x, y, text in words
                     if abs(x - columns[0]) < 2 and re.fullmatch(r"[0-9]{5,8}", text))
        for i, (y, text) in enumerate(ids):
            if text != number:
                continue
            lower = max(y - 13, (y + ids[i - 1][0]) / 2) if i else y - 10
            upper = min(y + 13, (y + ids[i + 1][0]) / 2) if i + 1 < len(ids) else y + 10
            cells = []
            for n, left in enumerate(columns):
                right = columns[n + 1] if n + 1 < len(columns) else float("inf")
                cell = [(x, pos, value) for x, pos, value in words if left - 1 <= x < right - 1 and lower < pos < upper]
                if any(abs(pos - y) >= 2 for _, pos, _ in cell):
                    raise SubmissionStatusError("Choose a company printed on an unambiguous single line.")
                cells.append(" ".join(value for _, _, value in sorted(cell)))
            matches.append(cells)
    if len(matches) != 1:
        raise SubmissionStatusError(NO_MATCH)
    return matches[0]


class TongaConsumptionTax:
    def status(self, reference):
        number, name = selection(reference)
        try:
            latest = current_path()
            archive = download_decision_pdf(HOST, EDITION, "Tonga CT")
            if sha256(archive).hexdigest() != EDITION_DIGEST:
                raise SubmissionStatusError("The classified CT report differs from the verified May 2025 edition.")
            old = selected_cells(archive, number, ARCHIVE_HEADER)
            if old[:2] != [number, name] or old[3:5] != ["Non Individual", "Company"]:
                raise SubmissionStatusError(NO_MATCH)
            started = datetime.strptime(old[5], "%d/%m/%Y").date()
            if started > EDITION_DAY:
                raise SubmissionStatusError(NO_MATCH)
            current = selected_cells(download_decision_pdf(HOST, latest, "Tonga CT"), number, CURRENT_HEADER)
            if current[:2] != [number, name]:
                raise SubmissionStatusError(NO_MATCH)
        except (KeyError, ValueError, OverflowError):
            raise SubmissionStatusError(NO_MATCH) from None
        return {"state": TONGA_CT_LISTED, "source": TONGA_CT_SOURCE, "ct_commencement_date": started.isoformat(),
                "classification_register_as_of": EDITION_DAY.isoformat(), "events": []}
