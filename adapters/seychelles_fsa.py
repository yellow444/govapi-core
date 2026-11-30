"""Read an FSA notice explicitly accepting surrender of a Seychelles dealer's licence."""
from contextlib import closing
from datetime import date, datetime, timedelta
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
from pathlib import Path
from time import monotonic
import re
import zlib

from adapters.submission_status import SubmissionStatusError
from public_case_watch import SC_SOURCE, SC_URL, sc_observation


HOST = "fsaseychelles.sc"
PREFIX = "/media-corner/regulatory-updates/"
LIMIT = 512 * 1024
TITLE = "Surrendering of Securities Dealer Licence of "
NOTICE = ("The Financial Services Authority (“FSA/Authority”) hereby gives notice to the general public, "
          "pursuant Section 4(1)(m) of the Financial Services Authority Act, 2013 (“FSA Act”), "
          "that the Securities Dealer Licence of ")
BETWEEN = " and that of the Securities Dealer Representative Licence of "
EFFECT = " have been surrendered as per the requirements of Section 30(1) of the FSA Act, effective "
MONTHS = "January February March April May June July August September October November December".split()


def selection(reference):
    parts = reference.split("|")
    if len(parts) in (4, 6) and re.fullmatch(r"[a-f0-9]{64}", parts[-1]):
        parts.pop()
    if (len(parts) not in (3, 5) or not 1 <= len(parts[0]) <= 400
            or not re.fullmatch(r"surrendering-of-securities-dealer-licence-of-[a-z0-9]+(?:-[a-z0-9]+)*", parts[0])
            or not re.fullmatch(r"SD[0-9]{3}", parts[1]) or not 1 <= len(parts[2]) <= 140
            or not parts[2].isprintable() or " ".join(parts[2].split()) != parts[2]):
        raise ValueError("Select the official dealer surrender notice slug, SD licence number and exact legal entity.")
    dates = ".".join(parts[3:]) if len(parts) == 5 else None
    if dates:
        sc_observation(dates)
    return parts[0], parts[1], parts[2], dates


def binding(reference):
    slug, licence, holder, dates = selection(reference)
    if not dates:
        raise ValueError("Add the observed surrender effective and publication dates before archiving.")
    return sha256(f"sc|fsa-dealer|{slug}|{licence}|{holder}|{dates}".encode()).hexdigest()


def get_notice(slug):
    for attempt in range(2):
        try:
            with closing(HTTPSConnection(HOST, timeout=7)) as conn:
                conn.request("GET", PREFIX + slug, headers={"Accept": "text/html", "Accept-Encoding": "gzip",
                                                           "Connection": "close", "User-Agent": "GovAPI public licence notice reader"})
                with conn.getresponse() as reply:
                    if reply.status != 200 or reply.headers.get_content_type() != "text/html":
                        raise SubmissionStatusError("FSA did not return its HTML notice.")
                    return read_response(reply)
        except (HTTPException, OSError):
            if attempt:
                raise SubmissionStatusError("The selected FSA notice could not be retrieved. A saved original may be used.") from None
        except zlib.error:
            raise SubmissionStatusError("FSA returned an unreadable compressed notice.") from None


def read_response(reply):
    coding = reply.getheader("Content-Encoding", "identity").lower()
    if coding not in ("gzip", "identity"):
        raise SubmissionStatusError("Unsupported FSA response encoding.")
    decoder = zlib.decompressobj(31) if coding == "gzip" else None
    raw = bytearray()
    received = 0
    deadline = monotonic() + 15
    while received <= LIMIT and monotonic() < deadline:
        block = reply.read1(min(16384, LIMIT + 1 - received))
        if not block:
            break
        received += len(block)
        raw.extend(decoder.decompress(block, LIMIT + 1 - len(raw)) if decoder else block)
        if len(raw) > LIMIT or received > LIMIT:
            break
        if decoder:
            if decoder.eof and not decoder.unused_data:
                return bytes(raw)
        elif b"</html>" in raw:
            return bytes(raw)
    raise SubmissionStatusError("FSA did not return a complete notice within the read limit.")


def text(node):
    return " ".join(node.get_text(" ", strip=True).split())


def effective_date(value):
    match = re.fullmatch(r"([A-Z][a-z]+) ([0-9]{1,2})(st|nd|rd|th), ([0-9]{4})\.", value)
    if not match:
        raise ValueError
    month, day_text, ordinal, year = match.groups()
    day = int(day_text)
    suffix = "th" if 10 < day % 100 < 14 else {1: "st", 2: "nd", 3: "rd"}.get(day % 10, "th")
    if ordinal != suffix:
        raise ValueError
    return date(int(year), MONTHS.index(month) + 1, day).isoformat()


def read_notice(raw, identity):
    from bs4 import BeautifulSoup

    slug, number, holder, pinned = identity
    html, end, _ = raw.partition(b"</html>")
    if not 1 <= len(raw) <= LIMIT or not end:
        raise SubmissionStatusError("Expected the complete, bounded official FSA notice.")
    try:
        soup = BeautifulSoup(html.decode("utf-8-sig"), "html.parser")
        canonical, = soup.select('link[rel="canonical"][href]')
        if canonical["href"] != SC_URL + "/" + slug:
            raise ValueError
        article, = soup.select('div.article-details[itemtype="https://schema.org/Article"]')
        headline, = article.select('h2[itemprop="headline"]')
        start = TITLE + f"{holder} ({number}) and Securities Dealer Representative Licence of "
        title = text(headline)
        match = re.fullmatch(r"(.{1,140}) \(SDR[0-9]{3}\)", title.removeprefix(start))
        if not title.startswith(start) or not match:
            raise ValueError
        representative = match[1]
        body, = article.select('[itemprop="articleBody"]')
        statement, = body.find_all(recursive=False)
        expected = NOTICE + holder + BETWEEN + representative + EFFECT
        if statement.name != "p" or not text(statement).startswith(expected):
            raise ValueError
        effective = effective_date(text(statement)[len(expected):])
        posted, = article.select('time[itemprop="datePublished"][datetime]')
        publication = datetime.fromisoformat(posted["datetime"])
        if (publication.utcoffset() != timedelta(hours=4)
                or text(posted) != f"{publication.day:02} {MONTHS[publication.month-1]} {publication.year}"):
            raise ValueError
        dates = f"{effective}.{publication.date().isoformat()}"
        if pinned and dates != pinned:
            raise ValueError
        result = sc_observation(dates)
    except (UnicodeError, ValueError, KeyError, TypeError):
        raise SubmissionStatusError("No matching FSA dealer surrender statement, licence and publication dates.") from None
    return {"state": result.pop("status"), **result, "source": SC_SOURCE, "events": []}


class DealerSurrender:
    def __init__(self, directory=None):
        self.recent = None
        self.directory = Path(directory).expanduser().resolve() if directory else None
        if self.directory and (not self.directory.is_dir()
                or any((p / ".git").exists() for p in (self.directory, *self.directory.parents))):
            raise ValueError("Set GOVAPI_SC_NOTICE_DIR to an existing private directory outside Git.")

    def status(self, reference):
        selected = selection(reference)
        digest = reference.rsplit("|", 1)[-1]
        saved = bool(re.fullmatch(r"[a-f0-9]{64}", digest)) and len(reference.split("|")) in (4, 6)
        if saved:
            if self.directory is None:
                raise SubmissionStatusError("Configure the private directory for this saved FSA notice.")
            path = self.directory / (digest + ".html")
            try:
                if path.resolve() != path or not path.is_file():
                    raise ValueError
                with path.open("rb") as stream:
                    raw = stream.read(LIMIT + 1)
                if len(raw) > LIMIT or sha256(raw).hexdigest() != digest:
                    raise ValueError
            except (OSError, ValueError):
                raise SubmissionStatusError("The saved FSA notice is unavailable or its digest differs.") from None
        else:
            recent = self.recent
            if recent and recent[0] == selected[0] and monotonic() - recent[1] < 45:
                raw = recent[2]
            else:
                raw = get_notice(selected[0])
                self.recent = (selected[0], monotonic(), raw)
        try:
            return {**read_notice(raw, selected), "retrieval": "operator-saved" if saved else "live"}
        except ImportError:
            raise SubmissionStatusError("Install beautifulsoup4 in the Core environment.") from None
