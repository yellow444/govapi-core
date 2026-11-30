"""Read the published service type for one company in the CBK e-money register."""

from hashlib import sha256
from http.client import HTTPException
import re
from urllib.request import Request, urlopen

from adapters.submission_status import SubmissionStatusError
from public_case_watch import KW_EMONEY, KW_SOURCE, KW_URL


LIMIT = 1024 * 1024
PAGE_TITLE = "e-Money Services Providers (EMSP)"
FAIL = "No unique company and supported Service Type in the CBK e-money register."


def binding(name):
    if not isinstance(name, str) or not 1 <= len(name) <= 240 or not name.isprintable() or name != " ".join(name.split()):
        raise ValueError("Choose the full company heading printed in the CBK register.")
    return sha256(f"kw|{name}".encode()).hexdigest()


def register_page():
    request = Request(KW_URL, headers={"Accept": "text/html", "User-Agent": "GovAPI public register reader"})
    try:
        with urlopen(request, timeout=15) as response:
            if response.status != 200 or response.url != KW_URL or response.headers.get_content_type() != "text/html":
                raise SubmissionStatusError("Expected the Central Bank of Kuwait's public e-money register.")
            raw = response.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise SubmissionStatusError("The CBK register exceeds the read limit.")
        return raw.decode("utf-8-sig")
    except (HTTPException, OSError, UnicodeError):
        raise SubmissionStatusError("The Central Bank of Kuwait register is unavailable.") from None


def register_class(html, name):
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        raise SubmissionStatusError("Install beautifulsoup4 in the Core environment.") from None

    def text(element):
        return " ".join(element.get_text(" ", strip=True).split())

    def one(elements):
        if len(elements) != 1:
            raise SubmissionStatusError(FAIL)
        return elements[0]

    page = BeautifulSoup(html, "html.parser")
    article = one(page.select("article.page-content"))
    if text(one(article.select("h1"))) != PAGE_TITLE:
        raise SubmissionStatusError(FAIL)
    listing = one(article.select("#mainAjaxContainer div.list-content"))
    matches = []
    for card in listing.select(":scope > div.list-item.list-office"):
        heading = one(card.select(":scope > h4"))
        counters = heading.select(":scope > span.counter")
        if counters:
            ordinal = one(counters)
            if not re.fullmatch(r"[0-9]+\.", text(ordinal)):
                raise SubmissionStatusError(FAIL)
            ordinal.decompose()
        if text(heading) == name:
            matches.append(card)
    card = one(matches)
    fields = []
    for row in card.select(":scope > ul > li"):
        labels = row.select(":scope > span.lbl")
        if any(text(label) == "Service Type" for label in labels):
            one(labels)
            fields.append(text(one(row.select(":scope > p.val"))))
    service_type = one(fields)
    if service_type not in KW_EMONEY:
        raise SubmissionStatusError(FAIL)
    return service_type


class KuwaitEmoneyRegister:
    def status(self, reference):
        binding(reference)
        return {"state": register_class(register_page(), reference), "source": KW_SOURCE, "source_url": KW_URL,
                "retrieval": "live", "events": []}
