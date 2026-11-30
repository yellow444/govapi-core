"""Verify one exact code and name in GRA's public clearing agent directory."""

import hashlib
import http.client
import re

from adapters.submission_status import SubmissionStatusError
from public_case_watch import GM_LISTED, GM_SOURCE, GM_URL


HOST = "asycuda.gra.gm"
PATH = "/asyworld/public/services"
LIMIT = 1024 * 1024


def selection(reference):
    code, sep, name = reference.partition("|")
    if (not sep or not re.fullmatch(r"[0-9]{10}", code) or not 1 <= len(name) <= 220
            or "|" in name or not name.isprintable() or name != " ".join(name.split())):
        raise ValueError("Select the exact published clearing agent code and full name.")
    return code, name


def binding(reference):
    selection(reference)
    return hashlib.sha256(f"gm|{reference}".encode()).hexdigest()


def read_page():
    connection = http.client.HTTPSConnection(HOST, timeout=10)
    try:
        # The portal's Find Clearing Agents button posts this fixed page selection.
        connection.request("POST", PATH, body=b"REQ_PAGE=C_AGENTS",
                           headers={"Accept": "text/html", "Content-Type": "application/x-www-form-urlencoded"})
        response = connection.getresponse()
        if response.status != 200 or response.headers.get_content_type() != "text/html":
            raise SubmissionStatusError("The GRA public clearing agent directory is unavailable.")
        raw = response.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise SubmissionStatusError("The GRA directory exceeds the read limit.")
        try:
            return raw.decode("utf-8-sig")
        except UnicodeError:
            raise SubmissionStatusError("The GRA directory returned invalid text.") from None
    finally:
        connection.close()


def directory_page():
    # Retry a dropped connection once. Both requests select the same public table.
    for attempt in range(2):
        try:
            return read_page()
        except (OSError, http.client.HTTPException):
            if attempt:
                raise SubmissionStatusError("Could not read the public GRA directory.") from None


def listed(html, code, name):
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        raise SubmissionStatusError("Install beautifulsoup4 in the Core environment.") from None

    def text(node):
        return " ".join(node.get_text(" ", strip=True).split())

    failure = "The directory did not confirm one exact clearing agent."
    tables = BeautifulSoup(html, "html.parser").select("table#tab-licensed-agents")
    if len(tables) != 1:
        raise SubmissionStatusError(failure)
    table = tables[0]
    titles = table.select(":scope > thead > tr > th.heading")
    headers = table.select(":scope > thead > tr")
    bodies = table.find_all("tbody", recursive=False)
    if len(titles) != 1 or text(titles[0]) != "Find Clearing Agents" or len(bodies) != 1:
        raise SubmissionStatusError(failure)
    columns = ("acode", "aname", "aaddress", "atelephone", "amobile1", "amobile2", "aemail")
    header_pairs = []
    for row in headers:
        cells = row.find_all("th", recursive=False)
        if len(cells) == len(columns) and all(cls in cell.get("class", []) for cell, cls in zip(cells, columns)):
            header_pairs.append(tuple(text(cell) for cell in cells[:2]))
    if header_pairs.count(("Code", "Name")) != 1:
        raise SubmissionStatusError(failure)
    matched = []
    for row in bodies[0].find_all("tr", recursive=False):
        cells = row.find_all("td", recursive=False)
        if len(cells) != len(columns) or any(cls not in cell.get("class", []) for cell, cls in zip(cells, columns)):
            raise SubmissionStatusError(failure)
        if text(cells[0]) == code:
            matched.append(text(cells[1]))
    if matched != [name]:
        raise SubmissionStatusError(failure)


class GambiaClearingAgent:
    def status(self, reference):
        code, name = selection(reference)
        listed(directory_page(), code, name)
        return {"state": GM_LISTED, "source": GM_SOURCE, "source_url": GM_URL, "retrieval": "live", "events": []}
