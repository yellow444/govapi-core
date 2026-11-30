"""Read one published merger decision from the Turkish Competition Board."""

from datetime import datetime
from hashlib import sha256
from html.parser import HTMLParser
from http.client import HTTPException, HTTPSConnection
import re
from unicodedata import normalize

from adapters.public_decision_pdf import read_decision_pages
from adapters.public_register_http import fetch_official_html, system_curl
from adapters.submission_status import SubmissionStatusError
from public_case_watch import REKABET_APPROVAL, REKABET_SOURCE


HOST = "www.rekabet.gov.tr"
LIMIT = 350_000
FILE = r"20[0-9]{2}-[0-9]{1,2}-[0-9]{1,5}"
NUMBER = r"[0-9]{2}-[0-9]{1,3}/[0-9]{1,5}-[0-9]{1,4}"
IDENTIFIER = r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}"
REFERENCE = re.compile(rf"({FILE})\|({NUMBER})\|({IDENTIFIER})")
HEADER = re.compile(r"^Rekabet Kurumu Başkanlığından, REKABET KURULU KARARI "
                    rf"Dosya Sayısı\s*:\s*({FILE}) \((?:Devralma|Birleşme|Ortak Girişim)\) "
                    rf"Karar Sayısı\s*:\s*({NUMBER}) Karar Tarihi\s*:\s*([0-9.]{{8,10}})\b")
SUBJECT = re.compile(r"\b[A-Z]\.\s*DOSYA KONUSU\s*:\s*(.*?)\s*(?:\([0-9]+\)\s*)?[A-Z]\.\s*DOSYA EVRELER[İI]")
CONCLUSION = re.compile(r"\b[A-Z]\.\s*SONUÇ\b")
# PDF positioning can split a word. Match the grant, appeal clause and vote
# after removing spacing, while retaining substantive punctuation.
GRANT = re.compile(r"iznetabiolduğuna;işlemsonucunda[^.;]{1,120}nedeniyleişlemeizinverilmesine,"
                   r"gerekçelikararıntebliğindenitibaren[0-9]{1,3}güniçinde[^.;]{5,110}"
                   r"OYBİRLİĞİilekararverilmiştir\.\Z")
OTHER_DISPOSITION = re.compile(r"koşul|şart|taahhüt|yükümlül|verilmemesine|reddine", re.I)


def plain(text):
    return " ".join(normalize("NFKC", text).split())


def compact(text):
    return "".join(plain(text).translate(str.maketrans({"’": "'", "‐": "-", "–": "-", "\u00ad": ""})).split())


class DecisionCard(HTMLParser):
    def __init__(self):
        super().__init__()
        self.depth = self.cards = 0
        self.in_table = self.in_cell = self.board_panel = False
        self.capture = None
        self.headers = []
        self.links = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "div":
            if not self.depth and "karar-single" in (attrs.get("class") or "").split():
                self.board_panel = False
                self.depth = 1
            elif self.depth:
                self.depth += 1
        if not self.depth:
            return
        if tag == "h4":
            self.capture = []
        if tag == "table" and self.board_panel:
            self.in_table = True
        if not self.in_table:
            return
        if tag == "th":
            self.headers.append([])
            self.capture = self.headers[-1]
        if tag == "td":
            self.in_cell = True
        if tag == "a" and self.in_cell:
            self.capture = []
            self.links.append((attrs.get("href"), self.capture))

    def handle_data(self, data):
        if self.capture is not None:
            self.capture.append(data)

    def handle_endtag(self, tag):
        if tag == "h4" and self.depth and self.capture is not None:
            self.board_panel = plain("".join(self.capture)) == "Kurul Kararı"
            self.cards += int(self.board_panel)
            self.capture = None
        if tag == "div" and self.depth:
            self.depth -= 1
            if not self.depth:
                self.board_panel = False
        if tag in {"a", "th", "td", "table"}:
            self.capture = None
        if tag == "td":
            self.in_cell = False
        if tag == "table":
            self.in_table = False


def read_card(path):
    if curl := system_curl():
        return fetch_official_html(curl, f"https://{HOST}{path}", LIMIT, "Rekabet")
    connection = HTTPSConnection(HOST, timeout=10)
    try:
        connection.request("GET", path, headers={"Accept": "text/html", "User-Agent": "GovAPI-Core/1"})
        with connection.getresponse() as response:
            if response.status != 200 or response.headers.get_content_type() != "text/html":
                raise SubmissionStatusError("The public Competition Board card could not be read.")
            raw = response.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise SubmissionStatusError("The public Competition Board card exceeded the read limit.")
        return raw
    except (OSError, HTTPException):
        raise SubmissionStatusError("The public Competition Board card could not be read.") from None
    finally:
        connection.close()


def board_date(value):
    return datetime.strptime(value, "%d.%m.%Y").date().isoformat()


def match_card(raw, number, pdf_path):
    parser = DecisionCard()
    try:
        parser.feed(raw.decode("utf-8-sig"))
        parser.close()
        headings = [plain("".join(parts)).partition(":") for parts in parser.headers]
        properties = {key.strip(): value.strip() for key, _, value in headings}
        (url, title), = parser.links
        date = board_date(properties["Kurul Karar Tarihi"])
        subject = compact("".join(title))
        if (parser.cards != 1 or len(headings) != 3 or properties["Kurul Karar No"] != number
                or properties["Kurul Karar Türü"] != "Birleşme ve Devralma" or url != pdf_path or not subject):
            raise ValueError
        return date, subject
    except (UnicodeError, KeyError, ValueError):
        raise SubmissionStatusError("The Competition Board card did not identify the selected merger decision.") from None


def confirm_decision(pages, file_number, decision_number, date, subject):
    first, previous, last = pages
    first = plain(first)
    header = HEADER.match(first)
    topics = SUBJECT.findall(first)
    if (not header or header.group(1, 2) != (file_number, decision_number)
            or len(topics) != 1 or compact(topics[0]) != subject):
        raise SubmissionStatusError("The original did not confirm the selected file, decision and transaction.")
    try:
        if board_date(header[3]) != date:
            raise ValueError
    except ValueError:
        raise SubmissionStatusError("The original did not confirm the Board date.") from None
    sections = CONCLUSION.split(plain(" ".join(dict.fromkeys((previous, last)))))
    if len(sections) != 2:
        raise SubmissionStatusError("The original did not identify a single conclusion.")
    conclusion = compact(sections[1])
    if (not GRANT.search(conclusion) or conclusion.count("işlemeizinverilmesine") != 1
            or OTHER_DISPOSITION.search(conclusion)):
        raise SubmissionStatusError("The conclusion did not confirm the supported grant of permission.")


class TurkiyeMergerDecision:
    def status(self, reference):
        match = REFERENCE.fullmatch(reference or "")
        if not match:
            raise ValueError("Configure the file number, decision number and official record identifier separated by |.")
        file_number, decision_number, identifier = match.groups()
        pdf_path = "/Karar?kararId=" + identifier
        card = read_card("/tr/KararlaIlgiliDavalar?kararId=" + identifier)
        date, subject = match_card(card, decision_number, pdf_path)
        pages = read_decision_pages(HOST, pdf_path, "Rekabet", (0, -2, -1))
        confirm_decision(pages, file_number, decision_number, date, subject)
        return {"state": REKABET_APPROVAL, "decision_date": date, "source": REKABET_SOURCE,
                "subject_digest": sha256(subject.encode()).hexdigest(), "events": []}
