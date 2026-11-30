"""Read the existence and date of one published Tribunal Suprême building-permit ruling."""

from datetime import date
from html.parser import HTMLParser
from http.client import HTTPException, HTTPSConnection
import re

from adapters.submission_status import SubmissionStatusError


HOST = "legimonaco.mc"
PREFIX = "/jurisprudence/tribunal-supreme/"
REFERENCE = re.compile(r"([0-9]{4})/([0-9]{2})-([0-9]{2})-([1-9][0-9]{0,7})")
LIMIT = 768 * 1024


class _Ruling(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.urls = []
        self.dates = []
        self.markers = set()
        self.numbers = []
        self.number_depth = 0
        self.disposition = False

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        classes = (values.get("class") or "").split()
        if tag == "meta" and values.get("property") == "og:url":
            self.urls.append(values.get("content"))
        if tag == "div":
            if "infoBlock" in classes and "number" in classes:
                self.number_depth = 1
            elif self.number_depth:
                self.number_depth += 1
            if "infoValue" in classes and "data-l10n-date" in values:
                self.dates.append(values["data-l10n-date"])
        if tag in ("div", "span") and ("infoValue" in classes or "infoItem" in classes):
            self.markers.add(values.get("data-l10n"))
        if tag == "section" and {"casePart", "dispositif"}.issubset(classes):
            self.disposition = True

    def handle_endtag(self, tag):
        if tag == "div" and self.number_depth:
            self.number_depth -= 1

    def handle_data(self, text):
        if self.number_depth and text.strip().isascii() and text.strip().isdecimal():
            self.numbers.append(text.strip())


def _result(raw, reference, number, decision_date):
    if len(raw) > LIMIT:
        raise SubmissionStatusError("The Legimonaco ruling exceeded the single-page limit.")
    page = _Ruling()
    try:
        page.feed(raw.decode("utf-8-sig"))
        page.close()
    except UnicodeError:
        raise SubmissionStatusError("The Legimonaco page could not be read.") from None
    path = PREFIX + reference
    official_urls = {f"https://{HOST}{prefix}{path}{suffix}" for prefix in ("", "/") for suffix in ("", "/")}
    required = {"cases", "juridiction_tribunal-supreme", "thematic_immobilier_permis_de_construire"}
    if (len(page.urls) != 1 or page.urls[0] not in official_urls or page.numbers != [number]
            or page.dates != [decision_date] or not required.issubset(page.markers) or not page.disposition):
        raise SubmissionStatusError("No matching published Supreme Tribunal building-permit decision was found.")
    return {"state": "Building permit court decision published", "decision_date": decision_date, "events": []}


class MonacoPlanningRuling:
    def status(self, reference):
        match = REFERENCE.fullmatch(reference or "")
        if not match:
            raise ValueError("Use the final year and dated IDBD segments of the Tribunal Suprême ruling URL.")
        decision_date = date.fromisoformat("-".join(match.groups()[:3])).isoformat()
        connection = HTTPSConnection(HOST, timeout=10)
        try:
            connection.request("GET", PREFIX + reference + "/", headers={"Accept": "text/html", "User-Agent": "GovAPI-Core/1"})
            response = connection.getresponse()
            if response.status != 200 or response.headers.get_content_type() != "text/html":
                raise SubmissionStatusError("The Legimonaco ruling could not be read.")
            return _result(response.read(LIMIT + 1), reference, match[4], decision_date)
        except (HTTPException, OSError):
            raise SubmissionStatusError("The Legimonaco ruling could not be read.") from None
        finally:
            connection.close()
