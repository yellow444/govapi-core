"""Read a selected Croatian constitutional complaint upheld in the official gazette."""

from contextlib import closing
from datetime import date
from http.client import HTTPException, HTTPSConnection
import re
from threading import Lock
from time import monotonic, sleep

from adapters.submission_status import SubmissionStatusError
from public_case_watch import CROATIA_SOURCE, CROATIA_UPHELD


HOST = "narodne-novine.nn.hr"
ONT = "http://data.europa.eu/eli/ontology#"
COURT = "Ustavni sud Republike Hrvatske"
MONTHS = ("siječnja", "veljače", "ožujka", "travnja", "svibnja", "lipnja",
          "srpnja", "kolovoza", "rujna", "listopada", "studenoga", "prosinca")
REFERENCE = re.compile(r"(U-III-[1-9][0-9]{0,5}/(?:19|20)[0-9]{2})\|((?:19|20)[0-9]{2})/([1-9][0-9]{0,2})/([1-9][0-9]{0,4})")


_request_lock = Lock()
_last_request = 0.0


def pace_request():
    global _last_request
    with _request_lock:
        wait = _last_request + 0.35 - monotonic()
        if wait > 0:
            sleep(wait)
        _last_request = monotonic()


def download(year, issue, act):
    path = f"/eli/sluzbeni/{year}/{issue}/{act}"
    allowed = rf"/clanci/sluzbeni/{year}_(?:0[1-9]|1[0-2])_{issue}_{act}\.html"
    try:
        for attempt in range(2):
            with closing(HTTPSConnection(HOST, timeout=6)) as connection:
                pace_request()
                connection.request("GET", path, headers={"Accept": "text/html"})
                with connection.getresponse() as response:
                    if attempt == 0 and response.status in (301, 302, 307, 308):
                        target = response.getheader("Location", "")
                        if not re.fullmatch(allowed, target):
                            break
                        path = target
                        continue
                    if response.status != 200 or response.headers.get_content_type() != "text/html":
                        break
                    body = response.read(1024 * 1024 + 1)
                    if len(body) <= 1024 * 1024:
                        return body.decode("utf-8-sig")
    except (OSError, HTTPException, UnicodeError):
        pass
    raise SubmissionStatusError("The official gazette entry could not be read.")


def one(nodes):
    if len(nodes) != 1:
        raise SubmissionStatusError("The selected gazette entry is missing or ambiguous.")
    return nodes[0]


def parse(html, number, eli):
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        raise SubmissionStatusError("Install beautifulsoup4 in the Core environment.") from None
    soup = BeautifulSoup(html, "html.parser")

    def metadata(field, resource=eli, attr="content"):
        node = one(soup.find_all("meta", attrs={"about": resource, "property": ONT + field}))
        return node.get(attr)

    def day(field):
        value = metadata(field)
        if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            raise SubmissionStatusError("The gazette date is missing.")
        try:
            return date.fromisoformat(value)
        except ValueError:
            raise SubmissionStatusError("The gazette date is invalid.") from None

    decision, publication = day("date_document"), day("date_publication")
    if publication < decision or publication.year != int(eli.split("/")[-3]):
        raise SubmissionStatusError("The gazette dates are inconsistent.")
    written_day = f"{decision.day}. {MONTHS[decision.month - 1]} {decision.year}."
    expected = f"Odluka Ustavnog suda Republike Hrvatske broj: {number} od {written_day}"
    if (metadata("type_document", attr="resource") != f"https://{HOST}/resource/authority/document-type/ODLUKA"
            or metadata("title", eli + "/hrv") != expected
            or one(soup.select(".articleDetails .title h2")).get_text(" ", strip=True) != expected):
        raise SubmissionStatusError("The selected gazette decision does not match this court case.")
    article = one(soup.select("div.article-column"))
    paragraphs = [" ".join(p.stripped_strings) for p in article.find_all("p", recursive=False)]
    markers = [i for i, text in enumerate(paragraphs) if text == "ODLUKU"]
    ruling = one(markers)
    signatures = [i for i, p in enumerate(paragraphs) if p.startswith("Broj:")]
    signature = one(signatures)
    if (paragraphs[0] != COURT or signature <= ruling + 1
            or paragraphs[signature] not in (f"Broj: {number}", f"Broj: {number} Zagreb, {written_day}")
            or paragraphs[ruling + 1] != "I. Ustavna tužba se usvaja."):
        raise SubmissionStatusError("The primary ruling does not explicitly uphold this complaint.")
    return {"state": CROATIA_UPHELD, "decision_date": decision.isoformat(),
            "publication_date": publication.isoformat(), "source": CROATIA_SOURCE, "events": []}


class CroatiaComplaint:
    def status(self, reference):
        matched = REFERENCE.fullmatch(reference)
        if not matched:
            raise ValueError("Use the court case number and the official gazette ELI year/issue/act.")
        number, year, issue, act = matched.groups()
        eli = f"https://{HOST}/eli/sluzbeni/{year}/{issue}/{act}"
        return parse(download(year, issue, act), number, eli)
