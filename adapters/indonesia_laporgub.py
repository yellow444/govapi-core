"""Read the current badge of one public Central Java LaporGub complaint."""

from contextlib import closing
from http.client import HTTPException, HTTPSConnection
import re

from adapters.submission_status import SubmissionStatusError
from public_case_watch import PUBLIC_LABELS


HOST = "laporgub.jatengprov.go.id"
SOURCE = "Central Java Provincial Government · LaporGub"
REFERENCE = re.compile(r"LG[A-Z]{2}[0-9]{8}")
LIMIT = 512 * 1024


def fetch(reference):
    try:
        with closing(HTTPSConnection(HOST, timeout=8)) as connection:
            connection.request("GET", f"/detail/{reference}.html", headers={"Accept": "text/html"})
            with connection.getresponse() as response:
                if response.status != 200 or response.headers.get_content_type() != "text/html":
                    raise SubmissionStatusError("The public provincial case page is unavailable.")
                raw = response.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise SubmissionStatusError("The provincial case page exceeds the read limit.")
        return raw.decode("utf-8-sig")
    except (HTTPException, OSError, UnicodeError):
        raise SubmissionStatusError("The provincial case page could not be read.") from None


def one(nodes):
    if len(nodes) != 1:
        raise SubmissionStatusError("Expected one matching case heading and public status badge.")
    return nodes[0]


def text(node):
    return " ".join(node.get_text(" ", strip=True).split())


def read_case(html, reference):
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        raise SubmissionStatusError("Install beautifulsoup4 in the Core environment.") from None
    soup = BeautifulSoup(html, "html.parser")
    if text(one(soup.select("head > title"))) != f"LaporGub! - Detail Aduan {reference}":
        raise SubmissionStatusError("The provincial page title does not match the case.")
    main = one(soup.select("main#main-content"))
    if text(one(main.select("h1"))) != "Detail Aduan":
        raise SubmissionStatusError("The provincial detail heading is missing.")
    heading = one([h for h in main.select("article h2") if text(h) == "Rincian Aduan"])
    identity = heading.parent
    header = identity.parent
    if text(one(identity.find_all("p", recursive=False))) != reference:
        raise SubmissionStatusError("The displayed complaint number is different.")
    # Current state and public visibility are paired in the header next to this exact identity.
    badges = one([child for child in header.find_all("div", recursive=False) if child is not identity])
    visibility = one(badges.find_all("span", class_="jenis-badge", recursive=False))
    status = text(one(badges.find_all("span", class_="status-badge", recursive=False)))
    if text(visibility) != "Public" or status not in PUBLIC_LABELS["id"]:
        raise SubmissionStatusError("The case has no supported public status.")
    return {"state": status, "source": SOURCE, "events": []}


class CentralJavaComplaint:
    def status(self, reference):
        reference = reference.upper()
        if not REFERENCE.fullmatch(reference):
            raise ValueError("Use the complete tracking code from a public Central Java complaint.")
        return read_case(fetch(reference), reference)
