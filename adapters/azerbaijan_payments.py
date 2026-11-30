"""Read a dated Azerbaijan payment institution licence event from the Central Bank."""
from collections import Counter
from contextlib import closing
from datetime import date, datetime
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
from io import BytesIO
import re
from urllib.parse import urlsplit
from zipfile import BadZipFile, ZipFile
from xml.etree.ElementTree import ParseError

from adapters.submission_status import SubmissionStatusError
from public_case_watch import AZ_SOURCE, az_observation


PAGE = "/page-854/payment-institutions?language=en"
MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
LIMIT = 512 * 1024
REVOKED = "List of payment institutions whose licenses have been revoked"
NO_MATCH = "No unique matching institution, licence and selected date in the two Central Bank records."


def name(value):
    return " ".join(value.split()).translate(str.maketrans("“”", '""'))


def selected(reference):
    parts = reference.split("|")
    if (len(parts) not in (3, 4) or parts[0] not in ("issued", "revoked")
            or not re.fullmatch(r"ÖT-[0-9]{3}", parts[1])
            or not 1 <= len(parts[2]) <= 220 or not parts[2].isprintable() or not name(parts[2])):
        raise ValueError("Select the event, licence number, legal name and published event date.")
    day = parts[3] if len(parts) == 4 else None
    if day is not None:
        az_observation(f"{parts[0]}.{day}")
    return parts[0], parts[1], name(parts[2]), day


def binding(reference):
    event, number, holder, day = selected(reference)
    if day is None:
        raise ValueError("Add the observed Central Bank date to the local selector before archiving this event.")
    return sha256(("az|payment-institution|" + "|".join((event, number, holder, day))).encode()).hexdigest()


def read_https(host, path, mime):
    try:
        with closing(HTTPSConnection(host, timeout=7)) as connection:
            connection.request("GET", path, headers={"Accept": mime, "Accept-Encoding": "identity",
                                                     "User-Agent": "GovAPI public licence reader"})
            with connection.getresponse() as response:
                if response.status != 200 or response.headers.get_content_type() != mime:
                    raise SubmissionStatusError("The Central Bank did not return the expected register format.")
                raw = response.read(LIMIT + 1)
        if not raw or len(raw) > LIMIT:
            raise SubmissionStatusError("The Central Bank document exceeded the supported size or was empty.")
        return raw
    except (HTTPException, OSError):
        raise SubmissionStatusError("The public Central Bank register could not be retrieved.") from None


def website(raw):
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(raw.decode("utf-8-sig"), "html.parser")
    if not soup.title or soup.title.get_text(strip=True) != "Central Bank of the Republic of Azerbaijan - Payment institutions":
        raise ValueError
    main, = soup.select("#urlEncode")
    dl, = main.find_all("dl", recursive=False)
    cards = dl.find_all(recursive=False)
    if not cards or len(cards) % 2:
        raise ValueError
    current = {}
    for dt, dd in zip(cards[::2], cards[1::2]):
        if dt.name != "dt" or dd.name != "dd":
            raise ValueError
        holder = name(dt.get_text(" ", strip=True))
        if holder in current:
            raise ValueError
        fields = {}
        table, = dd.find_all("table")
        for row in table.find_all("tr"):
            cells = row.find_all("td", recursive=False)
            if len(cells) != 2:
                raise ValueError
            label, value = (cell.get_text(" ", strip=True) for cell in cells)
            if label in fields:
                raise ValueError
            fields[label] = value
        current[holder] = fields["License number"], fields["License issue date"]
    heading, = [p for p in main.find_all("p", recursive=False) if name(p.get_text(" ", strip=True)) == REVOKED]
    listing = heading.find_next_sibling()
    if not listing or listing.name != "ul":
        raise ValueError
    revoked = Counter(name(li.get_text(" ", strip=True)) for li in listing.find_all("li", recursive=False))
    link, = [a for a in main.select("a.download_item[href]") if a.get_text(" ", strip=True).split()[:1] == ["Details"]]
    asset = urlsplit(link["href"])
    if (asset.scheme != "https" or asset.netloc != "uploads.cbar.az" or asset.query or asset.fragment
            or not re.fullmatch(r"/assets/[0-9a-f]{12,64}\.xlsx", asset.path)):
        raise ValueError
    return current, revoked, asset.path


def printed_day(value):
    if isinstance(value, datetime) and value.time().isoformat() == "00:00:00":
        return value.date().isoformat()
    if isinstance(value, date) and not isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, str):
        parsed = re.fullmatch(r"([0-9]{2})\.([0-9]{2})\.([0-9]{4})", value.strip())
        if parsed:
            day, month, year = map(int, parsed.groups())
            return date(year, month, day).isoformat()
    raise ValueError


def read_event(raw, identity, current, revoked):
    from openpyxl import load_workbook
    from openpyxl.utils.exceptions import InvalidFileException

    event, licence, holder, expected = identity
    try:
        with ZipFile(BytesIO(raw)) as archive:
            members = archive.infolist()
            if (len(raw) > LIMIT or not 1 <= len(members) <= 100
                    or len({m.filename for m in members}) != len(members)
                    or sum(m.file_size for m in members) > 4 * 1024 * 1024):
                raise ValueError
        with closing(load_workbook(BytesIO(raw), read_only=True, data_only=True, keep_links=False)) as book:
            sheet = book["Payment institutions"]
            if not 5 <= sheet.max_row <= 1000 or not 6 <= sheet.max_column <= 40:
                raise ValueError
            rows = list(sheet.values)
        if (rows[0][:6] != ("№", "Name of the institution", "TIN", "License", None, None)
                or rows[1][3:6] != ("number", "date of issue", "revocation date")):
            raise ValueError
        holder_rows = [r for r in rows[4:] if r[3] and isinstance(r[1], str) and name(r[1]) == holder]
        row, = [r for r in rows[4:] if r[3] == licence]
        if len(holder_rows) != 1 or row is not holder_rows[0]:
            raise ValueError
        issued = printed_day(row[4])
        if row[5] is None:
            number, issue_text = current[holder]
            if number != licence or printed_day(issue_text) != issued or revoked[holder] or event != "issued":
                raise ValueError
            actual = issued
        else:
            if holder in current or revoked[holder] != 1:
                raise ValueError
            if event == "revoked":
                actual = printed_day(row[5])
                if actual < issued:
                    raise ValueError
            else:
                actual = issued
        if expected is not None and actual != expected:
            raise ValueError
        return az_observation(f"{event}.{actual}")
    except (BadZipFile, InvalidFileException, KeyError, ParseError, TypeError, ValueError):
        raise SubmissionStatusError(NO_MATCH) from None


class PaymentLicence:
    def status(self, reference):
        identity = selected(reference)
        try:
            current, revoked, asset = website(read_https("www.cbar.az", PAGE, "text/html"))
            event = read_event(read_https("uploads.cbar.az", asset, MIME), identity, current, revoked)
        except ImportError:
            raise SubmissionStatusError("Install beautifulsoup4 and openpyxl in the Core environment.") from None
        except (AttributeError, KeyError, UnicodeError, ValueError):
            raise SubmissionStatusError(NO_MATCH) from None
        return {"state": event.pop("status"), **event, "source": AZ_SOURCE, "retrieval": "live", "events": []}
