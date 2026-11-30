"""Read a selected award from Bangladesh Public Procurement Authority's English register."""

from contextlib import closing
from datetime import datetime
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
from pathlib import Path
import re
from urllib.parse import urlsplit

from adapters.submission_status import SubmissionStatusError
from public_case_watch import BANGLADESH_AWARD, BANGLADESH_SOURCE


HOST = "www.bppa.gov.bd"
LIMIT = 1024 * 1024


def selected(reference):
    if not reference.startswith("bppa:"):
        raise ValueError("Choose a BPPA contract award reference.")
    reference = reference.removeprefix("bppa:")
    parts = reference.split("|")
    if (len(parts) not in (4, 5) or not re.fullmatch(r"[1-9][0-9]{0,8}", parts[0])
            or any(not 1 <= len(v) <= 400 or v != " ".join(v.split()) or not v.isprintable() for v in parts[1:4])
            or len(parts) == 5 and not re.fullmatch(r"[0-9a-f]{64}", parts[4])):
        raise ValueError("Provide the BPPA award ID, invitation reference, package number and supplier.")
    return parts


def award_binding(reference):
    identity = "|".join(selected(reference)[:4])
    return sha256(("bd|bppa|" + identity).encode("utf-8")).hexdigest()


def page_path(record):
    return f"/contract-award-details/contract-awards-{record}.html"


def fetch(record):
    try:
        with closing(HTTPSConnection(HOST, timeout=12)) as client:
            client.request("GET", page_path(record), headers={
                "Accept": "text/html", "Accept-Encoding": "identity", "Connection": "close",
                "User-Agent": "GovAPI-Core public contract lookup",
            })
            with client.getresponse() as response:
                if response.status != 200 or response.headers.get_content_type() != "text/html":
                    raise SubmissionStatusError("The BPPA award detail is unavailable.")
                raw = bytearray()
                while len(raw) < LIMIT:
                    chunk = response.read1(min(16384, LIMIT - len(raw)))
                    if not chunk:
                        break
                    raw.extend(chunk)
                    if b"</html>" in raw[-(len(chunk) + 7):].lower():
                        break
                return bytes(raw)
    except (HTTPException, OSError):
        raise SubmissionStatusError("Could not retrieve the public BPPA detail. A retained original can be used locally.") from None


def only(nodes):
    if len(nodes) != 1:
        raise SubmissionStatusError("Expected one matching BPPA award field.")
    return nodes[0]


def text(tag):
    return " ".join(tag.get_text(" ", strip=True).split())


def day(value):
    if not re.fullmatch(r"[0-9]{2}/[0-9]{2}/[0-9]{4}", value):
        raise SubmissionStatusError("Unrecognized BPPA calendar day.")
    try:
        return datetime.strptime(value, "%d/%m/%Y").date().isoformat()
    except ValueError:
        raise SubmissionStatusError("Invalid BPPA calendar day.") from None


def read_card(raw, identity):
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        raise SubmissionStatusError("Install beautifulsoup4 in the Core environment.") from None
    if len(raw) > LIMIT or not raw.rstrip().lower().endswith(b"</html>") or b"\0" in raw:
        raise SubmissionStatusError("The BPPA award page is incomplete or oversized.")
    try:
        doc = BeautifulSoup(raw.decode("utf-8-sig"), "html.parser")
    except UnicodeError:
        raise SubmissionStatusError("Expected an English UTF-8 award detail.") from None
    record, invitation, package, supplier = identity
    language_links = []
    for link in doc.select("a[href]"):
        url = urlsplit(link["href"])
        if url.hostname == "bangla.bppa.gov.bd" and url.path.startswith("/contract-award-details/"):
            language_links.append(url.path)
    if language_links != [page_path(record)]:
        raise SubmissionStatusError("The official card links to a different record.")
    panel = only(doc.select("#bodyContent .panel-body.table-responsive"))
    if (text(only(panel.select("h5"))) != "Invitation for Contract Awards Detail"
            or text(only(panel.select("h4"))) != "GOVERNMENT OF THE PEOPLE'S REPUBLIC OF BANGLADESH"):
        raise SubmissionStatusError("Expected the government contract award detail.")
    table = only(panel.select("table.table-condensed"))
    if len([h for h in table.select("h3") if text(h) == "INFORMATION ON AWARD"]) != 1:
        raise SubmissionStatusError("The award section is missing or ambiguous.")
    values = {}
    for row in table.select("tr"):
        cells = row.find_all(["th", "td"], recursive=False)
        if [c.name for c in cells] == ["th", "th", "td"] and text(cells[1]) == ":":
            values.setdefault(text(cells[0]), []).append(text(cells[2]))
    expected = {"Invitation/Proposal Reference No": invitation, "Tender/Proposal Package No": package,
                "Name of Supplier/Contractor/Consultant": supplier,
                "Is the Contract Signed with the same person stated in the NOA": "Yes"}
    if any(only(values.get(key, [])) != value for key, value in expected.items()):
        raise SubmissionStatusError("The contract or the supplier named in the notification does not match.")
    notified = day(only(values.get("Date of Notification of Award", [])))
    signed = day(only(values.get("Date of Contract Signing", [])))
    if signed < notified:
        raise SubmissionStatusError("The published signing day precedes the award notification.")
    return {"state": BANGLADESH_AWARD, "notification_date": notified, "contract_signing_date": signed,
            "source": BANGLADESH_SOURCE, "events": []}


class BangladeshAward:
    def __init__(self, directory=None):
        self.directory = Path(directory).expanduser().resolve() if directory else None
        if self.directory and (not self.directory.is_dir()
                or any((p / ".git").exists() for p in (self.directory, *self.directory.parents))):
            raise ValueError("Set GOVAPI_BD_AWARD_DIR to a private directory outside Git.")

    def status(self, reference):
        parts = selected(reference)
        if len(parts) == 4:
            raw = fetch(parts[0])
        else:
            if self.directory is None:
                raise SubmissionStatusError("The retained BPPA report directory is not configured.")
            path = self.directory / (parts[4] + ".html")
            try:
                if path.resolve() != path or not path.is_file():
                    raise OSError
                with path.open("rb") as handle:
                    raw = handle.read(LIMIT + 1)
            except OSError:
                raise SubmissionStatusError("The selected local award original is unavailable.") from None
            if sha256(raw).hexdigest() != parts[4]:
                raise SubmissionStatusError("The saved original does not match its selected SHA-256 digest.")
        return {**read_card(raw, parts[:4]), "retrieval": "live" if len(parts) == 4 else "retained"}


class BangladeshServices:
    def __init__(self, awards, office):
        self.awards = awards
        self.office = office

    def status(self, reference):
        if reference.startswith("bppa:"):
            return {"kind": "BPPA supplier contract award", **self.awards.status(reference)}
        if self.office is None:
            raise SubmissionStatusError("Configure D-Nothi training access for an office receipt.")
        return {"kind": "DAK movement", **self.office.status(reference)}
