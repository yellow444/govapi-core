"""Read one published BCTL Governing Board grant to the selected bank."""
from datetime import date
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
import re

from adapters.submission_status import SubmissionStatusError
from public_case_watch import TL_GRANT, TL_SOURCE, TL_URL, tl_publication

HOST = "www.bancocentral.tl"
LIMIT = 1024 * 1024
TITLE = "Board of Directors of Banco Central de Timor-Leste Approves Definitive License for "
MONTHS = "January February March April May June July August September October November December".split()
FAIL = "The selected bank or publication date does not match a definitive Level C licence grant."


def selector(reference):
    parts = reference.split("|")
    if len(parts) != 3:
        raise ValueError("Choose the BCTL article key, exact bank name and printed date.")
    article, name, published = parts
    if (not re.fullmatch(r"[a-f0-9]{32}", article) or not 1 <= len(name) <= 200
            or not name.isprintable() or name != " ".join(name.split())):
        raise ValueError("Use an official article key and its complete bank name.")
    tl_publication(published)
    return article, name, published


def binding(reference):
    selector(reference)
    return sha256(("tl|" + reference).encode()).hexdigest()


def read_article(article):
    connection = HTTPSConnection(HOST, timeout=15)
    try:
        connection.request("GET", f"/news/public/detail/{article}/", headers={"Accept": "text/html"})
        response = connection.getresponse()
        if response.status != 200 or response.headers.get_content_type() != "text/html":
            raise SubmissionStatusError("The official BCTL article is unavailable.")
        raw = response.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise SubmissionStatusError("The BCTL article exceeds the size limit.")
        return raw.decode("utf-8-sig")
    except (OSError, HTTPException, UnicodeError):
        raise SubmissionStatusError("Could not read the BCTL press release.") from None
    finally:
        connection.close()


def verify_grant(html, name, published):
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        raise SubmissionStatusError("Install beautifulsoup4 in the Core environment.") from None

    def one(elements):
        if len(elements) != 1:
            raise SubmissionStatusError(FAIL)
        return elements[0]

    def text(element):
        return " ".join(element.get_text().split())

    page = BeautifulSoup(html, "html.parser")
    story = one(page.select("main#news-content > main.news-detail"))
    head = one(story.select(":scope > section.news-head"))
    if (text(one(head.select(".news-badge"))) != "Press Release"
            or text(one(head.select(".news-title"))) != TITLE + name):
        raise SubmissionStatusError(FAIL)
    day = date.fromisoformat(published)
    printed = f"{day.day:02} {MONTHS[day.month - 1]} {day.year}"
    stamp = one(head.select(".news-meta > span:has(> i.bi-calendar3)"))
    if text(stamp) != printed:
        raise SubmissionStatusError(FAIL)
    content = one(story.select(":scope > .row > .col-lg-8 > .news-content"))
    paragraphs = [text(p) for p in content.select(":scope > p") if text(p)]
    dateline = f"Dili, {day.day} {MONTHS[day.month - 1]} {day.year}"
    opening = (dateline + " – The Governing Board of Banco Central de Timor-Leste (BCTL) "
               + f"officially granted a Level C bank license to {name}, authorizing its operation within Timor-Leste.")
    if not paragraphs or not paragraphs[0].startswith(opening) or sum(
            p.count("officially granted a Level C bank license to ") for p in paragraphs) != 1:
        raise SubmissionStatusError(FAIL)


class TimorBankGrant:
    def status(self, reference):
        article, name, day = selector(reference)
        verify_grant(read_article(article), name, day)
        return {"state": TL_GRANT, "source": TL_SOURCE, "source_url": TL_URL,
                "notice_published_on": day, "retrieval": "live", "events": []}
