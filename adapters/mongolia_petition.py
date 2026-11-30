"""Read the support milestone on one public State Great Khural petition."""

from contextlib import closing
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
import re
from uuid import UUID

from adapters.submission_status import SubmissionStatusError
from public_case_watch import MONGOLIA_REACHED, MONGOLIA_SOURCE


HOST = "petition.parliament.mn"
LIMIT = 1024 * 1024
REACHED = "Дэмжигчдийн тоо хүрсэн"


def petition_binding(reference):
    return sha256(f"mn|{reference}".encode()).hexdigest()


def read_page(path):
    try:
        with closing(HTTPSConnection(HOST, timeout=8)) as connection:
            connection.request("GET", path, headers={"Accept": "text/html"})
            with connection.getresponse() as response:
                if response.status != 200 or response.headers.get_content_type() != "text/html":
                    raise SubmissionStatusError("The public petition page is unavailable.")
                raw = response.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise SubmissionStatusError("The public petition page exceeds the size limit.")
        return raw.decode("utf-8-sig")
    except (HTTPException, OSError, UnicodeError):
        raise SubmissionStatusError("Could not read the parliamentary petition page.") from None


def one(nodes):
    if len(nodes) != 1:
        raise SubmissionStatusError("Expected a single matching field on the petition.")
    return nodes[0]


def counters(panel):
    if one(panel.select("h1")).get_text(" ", strip=True) != REACHED:
        raise SubmissionStatusError("The petition does not show the supported milestone.")
    bar = one(panel.select(".c-progress-bar"))
    counts = []
    for label in ("хүн зурсан", "гарын үсэг цуглуулах"):
        caption = one([span for span in bar.find_all("span") if span.get_text(strip=True) == label])
        value = one(caption.parent.find_all("h4", recursive=False)).get_text(strip=True)
        if not re.fullmatch(r"(?:[1-9][0-9]{0,8}|[1-9][0-9]{0,2}(?:,[0-9]{3}){1,2})", value):
            raise SubmissionStatusError("Unrecognized signature count.")
        counts.append(int(value.replace(",", "")))
    return counts


class MongoliaPetition:
    def status(self, reference):
        uid, _, number = reference.partition("|")
        if str(UUID(uid)) != uid or not re.fullmatch(r"PN-[0-9]{6}-[0-9]{1,10}", number):
            raise ValueError("Choose the page UUID and complete public petition number.")
        try:
            from bs4 import BeautifulSoup
        except ImportError:
            raise SubmissionStatusError("Install beautifulsoup4 in the Core environment.") from None
        path = "/Detail?id=" + uid
        page = BeautifulSoup(read_page(path), "html.parser")
        if one(page.select('meta[property="og:url"]')).get("content") != f"https://{HOST}{path}":
            raise SubmissionStatusError("The petition page identifier differs.")
        detail = one(page.select("#Detail"))
        field = one(detail.select("span.pet-no"))
        label = one(field.parent.find_all("label", recursive=False))
        if label.get_text(strip=True) != "Өргөдлийн дугаар:" or field.get_text(strip=True) != number:
            raise SubmissionStatusError("The selected petition number differs.")
        mobile = counters(one(detail.select(".mob-block")))
        desktop = counters(one(detail.select(".mob-none")))
        if mobile != desktop or mobile[0] < mobile[1]:
            raise SubmissionStatusError("The published support total and threshold disagree.")
        return {"state": MONGOLIA_REACHED, "source": MONGOLIA_SOURCE, "events": []}
