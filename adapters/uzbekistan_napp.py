"""Read a NAPP crypto-exchange licence reissue from the English public register."""
from contextlib import closing
from datetime import date
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
from pathlib import Path
import re

from adapters.submission_status import SubmissionStatusError
from public_case_watch import UZ_SOURCE, uz_observation


HOST = "napp.uz"
PATH = "/en/pages/erlsp"
LIMIT = 1024 * 1024
TITLE = "Electronic register of licenses by types of service providers in the field of crypto-assets turnover."
HEADERS = ("#", "Legal entity name – licensee, organizational and legal form, location (postal address), e-mail address, telephone",
           "Information on the founders' shares in the charter capital (fund)", "Licence index and number",
           "License issue date", "Grounds and dates for re-issuance, suspension, renewal, termination, cancellation of license",
           "Link to graphic image")
MONTHS = "January February March April May June July August September October November December".split()
ORDER = "Order of the Director of the National Agency for Prospective Projects of the Republic of Uzbekistan dated "
GROUNDS = {"license reissued due to the reorganization of the licensee": "reorganization",
           "the license was reissued due to a change of address": "address"}


def selected(reference):
    parts = reference.split("|")
    if (len(parts) not in (4, 5) or not re.fullmatch(r"CE #[0-9]{4}", parts[0])
            or not 1 <= len(parts[1]) <= 240 or not parts[1].isprintable() or " ".join(parts[1].split()) != parts[1]
            or parts[2] not in ("Joint-Stock Company", "Limited Liability Company")
            or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", parts[3])
            or len(parts) == 5 and not re.fullmatch(r"[0-9a-f]{64}", parts[4])):
        raise ValueError("Select the CE licence number, legal name, corporate form and issue date printed by NAPP.")
    date.fromisoformat(parts[3])
    return parts


def binding(reference):
    return sha256(("uz|napp-exchange|" + "|".join(selected(reference)[:4])).encode()).hexdigest()


def fetch():
    try:
        with closing(HTTPSConnection(HOST, timeout=12)) as conn:
            conn.request("GET", PATH, headers={"Accept": "text/html", "Accept-Encoding": "identity",
                                             "User-Agent": "GovAPI public licence lookup"})
            with conn.getresponse() as response:
                if response.status != 200 or response.headers.get_content_type() != "text/html":
                    raise SubmissionStatusError("NAPP did not return the English register.")
                return response.read(LIMIT + 1)
    except (HTTPException, OSError):
        raise SubmissionStatusError("The public NAPP register could not be retrieved. Use a retained original if available.") from None


def text(tag):
    return " ".join(tag.get_text(" ", strip=True).split())


def decision(memo):
    match = re.fullmatch(re.escape(ORDER) + r"(?:([A-Z][a-z]+) ([0-9]{1,2}), ([0-9]{4})|([0-9]{1,2}) ([A-Z][a-z]+) ([0-9]{4})), No\. [0-9]+[,:] (.+?)\.?", memo)
    if not match or match[7] not in GROUNDS:
        raise ValueError
    month, day, year = (match[1], match[2], match[3]) if match[1] else (match[5], match[4], match[6])
    return GROUNDS[match[7]], date(int(year), MONTHS.index(month) + 1, int(day)).isoformat()


def read_register(raw, identity):
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        raise SubmissionStatusError("Install beautifulsoup4 in the Core environment.") from None
    if not raw or len(raw) > LIMIT or not raw.rstrip().lower().endswith(b"</html>"):
        raise SubmissionStatusError("Expected a complete, bounded English NAPP register.")
    try:
        soup = BeautifulSoup(raw.decode("utf-8-sig"), "html.parser")
        heading, = [h for h in soup.select("h3") if text(h) == TITLE]
        listing, archive = soup.select("div.info-p > table")
        if (archive.parent is not listing.parent or heading.find_next("table") is not listing
                or not re.fullmatch(r"Electronic registry of inactive licenses \([0-9]{4}-[0-9]{4}\)",
                                    text(archive.find_previous_sibling("p")))):
            raise ValueError
        rows = listing.find_all("tr")
        if tuple(text(c) for c in rows[0].find_all(["td", "th"], recursive=False)) != HEADERS:
            raise ValueError
        section = None
        matches = []
        for row in rows[1:]:
            cells = row.find_all(["td", "th"], recursive=False)
            if len(cells) == 1 and cells[0].get("colspan") == "7":
                section = text(cells[0])
                continue
            if len(cells) != 7 or any(c.has_attr("colspan") or c.has_attr("rowspan") for c in cells):
                raise ValueError
            if text(cells[3]) == identity[0]:
                matches.append((section, cells))
        (section, cells), = matches
        if section != "CRYPTO-EXCHANGE":
            raise ValueError
        name = cells[1].find("p", recursive=False)
        if not name or list(name.stripped_strings) != list(identity[1:3]):
            raise ValueError
        d, m, y = re.fullmatch(r"([0-9]{2})\.([0-9]{2})\.([0-9]{4})", text(cells[4])).groups()
        issued = date(int(y), int(m), int(d)).isoformat()
        if issued != identity[3]:
            raise ValueError
        reason, ordered = decision(text(cells[5]))
        event = uz_observation(f"{reason}.{ordered}.{issued}")
    except (AttributeError, IndexError, UnicodeError, ValueError):
        raise SubmissionStatusError("No unique matching crypto-exchange licence with a supported NAPP reissue order.") from None
    return {"state": event["status"], "order_date": ordered, "licence_issue_date": issued, "source": UZ_SOURCE, "events": []}


class NappExchange:
    def __init__(self, directory=None):
        self.directory = Path(directory).expanduser().resolve() if directory else None
        if self.directory and (not self.directory.is_dir()
                or any((p / ".git").exists() for p in (self.directory, *self.directory.parents))):
            raise ValueError("Set GOVAPI_UZ_NAPP_DIR to a private register directory outside Git.")

    def status(self, reference):
        parts = selected(reference)
        if len(parts) == 4:
            raw = fetch()
        else:
            if self.directory is None:
                raise SubmissionStatusError("Configure the directory containing the retained NAPP register.")
            path = self.directory / (parts[4] + ".html")
            try:
                if path.resolve() != path or not path.is_file():
                    raise OSError
                with path.open("rb") as handle:
                    raw = handle.read(LIMIT + 1)
                if len(raw) > LIMIT or sha256(raw).hexdigest() != parts[4]:
                    raise ValueError
            except (OSError, ValueError):
                raise SubmissionStatusError("The selected NAPP original is unavailable or its SHA-256 differs.") from None
        return {**read_register(raw, parts[:4]), "retrieval": "live" if len(parts) == 4 else "operator-saved"}
