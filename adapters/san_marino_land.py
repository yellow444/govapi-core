"""Read one dated State Congress resolution listed in UPTE's land-acquisition register."""

from datetime import date
from html.parser import HTMLParser
from http.client import HTTPException, HTTPSConnection
import re
from urllib.parse import urljoin, urlsplit

from adapters.submission_status import SubmissionStatusError


HOST = "www.gov.sm"
PATH = ("/pub2/GovSM/Dipartimenti/Dipartimento-Territorio-e-Ambiente/"
        "Ufficio-Pianificazione-Territoriale-e-per-l-Edilizia/Espropri.html")
LIMIT = 512 * 1024
REFERENCE = re.compile(r"([0-9]{4}-[0-9]{2}-[0-9]{2})\|([1-9][0-9]{0,3})")
MONTHS = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
ITALIAN_DATE = r"([0-9]{1,2}\s+(?:" + "|".join(MONTHS) + r")\s+[0-9]{4}|[0-9]{1,2}/[0-9]{1,2}/(?:[0-9]{4}|[0-9]{2}))"
CAPTION = re.compile(r"delibera (?:del )?congresso di stato n\.\s*([0-9]+)\s+del\s+" + ITALIAN_DATE + r"\b", re.I)
PUBLISHED = re.compile(r"\(\s*data di pubblicazione\s*:?\s*" + ITALIAN_DATE + r"\s*\)", re.I)


def _date(text):
    if "/" in text:
        day, month, year = text.split("/")
        # Some captions in the register established under Law 140/2017 use DD/MM/YY.
        year = "20" + year if len(year) == 2 else year
        month_number = int(month)
    else:
        day, month, year = text.split()
        month_number = MONTHS.index(month.lower()) + 1
    return date(int(year), month_number, int(day)).isoformat()


class _Register(HTMLParser):
    def __init__(self, number, meeting_date):
        super().__init__(convert_charrefs=True)
        self.number = number
        self.meeting_date = meeting_date
        self.sections = []
        self.heading = None
        self.row = None
        self.link = None
        self.links = []
        self.matches = []

    def handle_starttag(self, tag, attrs):
        if tag == "section":
            self.sections.append(False)
        elif tag == "h4" and self.sections:
            self.heading = []
        elif tag == "li" and any(self.sections):
            self.row = []
            self.links = []
        elif tag == "a" and self.row is not None:
            self.link = []
            self.href = dict(attrs).get("href") or ""

    def handle_data(self, data):
        for field in (self.heading, self.row, self.link):
            if field is not None:
                field.append(data)

    def handle_endtag(self, tag):
        if tag == "section" and self.sections:
            self.sections.pop()
        elif tag == "h4" and self.heading is not None:
            text = " ".join("".join(self.heading).lower().split())
            self.sections[-1] = text.startswith("delibere di espropriazione - pubblicazione")
            self.heading = None
        elif tag == "a" and self.link is not None:
            self.links.append((" ".join("".join(self.link).split()), self.href))
            self.link = None
        elif tag == "li" and self.row is not None:
            for caption, href in self.links:
                match = CAPTION.match(caption)
                if match and match[1] == self.number and _date(match[2]) == self.meeting_date:
                    self.matches.append((href, " ".join("".join(self.row).split())))
            self.row = None


def _result(raw, number, meeting_date):
    if len(raw) > LIMIT:
        raise SubmissionStatusError("The San Marino register exceeded its read limit.")
    page = _Register(number, meeting_date)
    try:
        page.feed(raw.decode("utf-8-sig"))
        page.close()
        if len(page.matches) != 1:
            raise ValueError
        href, row = page.matches[0]
        asset = urlsplit(urljoin(f"https://{HOST}{PATH}", href))
        dates = PUBLISHED.findall(row)
        if (asset.scheme != "https" or asset.netloc != HOST or not asset.path.startswith("/pub2/GovSM/dam/jcr:")
                or not asset.path.lower().endswith(".pdf") or len(dates) != 1):
            raise ValueError
        published = _date(dates[0])
    except (ValueError, IndexError, UnicodeError):
        raise SubmissionStatusError("No unique dated State Congress resolution was found in the UPTE list.") from None
    return {"state": "State Congress resolution listed in land-acquisition register",
            "publication_date": published, "events": []}


class SanMarinoLandResolution:
    def status(self, reference):
        match = REFERENCE.fullmatch(reference or "")
        if not match:
            raise ValueError("Use the resolution date and State Congress resolution number separated by |.")
        meeting_date = date.fromisoformat(match[1]).isoformat()
        connection = HTTPSConnection(HOST, timeout=10)
        try:
            connection.request("GET", PATH, headers={"Accept": "text/html", "User-Agent": "GovAPI-Core/1"})
            response = connection.getresponse()
            if response.status != 200 or response.headers.get_content_type() != "text/html":
                raise SubmissionStatusError("The UPTE resolution list could not be read.")
            return _result(response.read(LIMIT + 1), match[2], meeting_date)
        except (HTTPException, OSError):
            raise SubmissionStatusError("The UPTE resolution list could not be read.") from None
        finally:
            connection.close()
