"""Read one supplier offer from its retained Bahrain Tender Board opening report."""

from hashlib import sha256
import json
from pathlib import Path
import re

from adapters.submission_status import SubmissionStatusError
from public_case_watch import BAHRAIN_OPENED, BAHRAIN_SOURCE, fixed_alias


LIMIT = 2 * 1024 * 1024
HEADERS = ["S.No.", "Supplier Name", "Offer Type", "Total Quoted Value", "Status"]


def compact(value):
    return " ".join(value.split())


def offer_binding(case):
    encoded = json.dumps(case, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return sha256(b"bh|opening|" + encoded).hexdigest()


def one(nodes):
    if len(nodes) != 1:
        raise SubmissionStatusError("Expected one matching field in the official opening report.")
    return nodes[0]


def text(tag):
    return compact(tag.get_text(" ", strip=True))


def outcome(raw, case):
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        raise SubmissionStatusError("Install beautifulsoup4 in the Core environment.") from None
    if not 0 < len(raw) <= LIMIT or b"\x00" in raw:
        raise SubmissionStatusError("The saved opening report is empty or too large.")
    try:
        soup = BeautifulSoup(raw.decode("utf-8-sig"), "html.parser")
    except UnicodeError:
        raise SubmissionStatusError("Expected an English UTF-8 opening report.") from None
    if text(one(soup.select("title"))) != "Tender Opening Report":
        raise SubmissionStatusError("Expected a Tender Opening Report.")
    form = one(soup.select("form[name=OpeningStatusFrm]"))
    headings = [text(h) for h in form.select("h2")]
    if headings != ["Tender Opening Report", "Tender (PA Ref.) No : " + case["tender_reference"]]:
        raise SubmissionStatusError("The report belongs to a different tender.")
    tables = [t for t in form.select("table") if [text(h) for h in t.select("th")] == HEADERS]
    table = one(tables)
    matches = []
    for row in table.select("tr"):
        if row.find_parent("table") is not table or row.find("th"):
            continue
        cells = row.find_all("td", recursive=False)
        if len(cells) == 1 and cells[0].get("colspan") == "5" and not text(cells[0]):
            continue
        if len(cells) != len(HEADERS) or any(c.has_attr("rowspan") or c.has_attr("colspan") for c in cells):
            raise SubmissionStatusError("Unrecognized bidder-row layout.")
        serial, supplier, offer, _, state = map(text, cells)
        if not re.fullmatch(r"[1-9][0-9]*-\[[1-9][0-9]*\]", serial):
            raise SubmissionStatusError("Unrecognized bidder-row identifier.")
        if supplier == case["supplier"] and offer == case["offer"]:
            matches.append(state)
    if one(matches) != BAHRAIN_OPENED:
        raise SubmissionStatusError("The selected offer has no supported opening outcome.")
    return BAHRAIN_OPENED


class BahrainOpening:
    def __init__(self, directory):
        self.directory = Path(directory).expanduser().resolve()
        if not self.directory.is_dir() or any((p / ".git").exists() for p in (self.directory, *self.directory.parents)):
            raise ValueError("Set GOVAPI_BH_REPORTS_DIR to a private directory outside Git.")

    def path(self, name):
        path = self.directory / name
        if path.resolve() != path:
            raise SubmissionStatusError("Keep Bahrain report files inside the configured directory.")
        return path

    def read(self, name, limit):
        path = self.path(name)
        try:
            if not path.is_file():
                raise OSError
            with path.open("rb") as handle:
                data = handle.read(limit + 1)
            if len(data) > limit:
                raise OSError
            return data
        except OSError:
            raise SubmissionStatusError("A private Bahrain report file is unavailable or too large.") from None

    def selection(self, slot):
        if not fixed_alias(slot):
            raise ValueError("Choose a local Bahrain report slot.")
        try:
            case = json.loads(self.read(slot + ".json", 4096))
            if not isinstance(case, dict) or set(case) != {"tender_reference", "supplier", "offer"}:
                raise ValueError
            for value in case.values():
                if not isinstance(value, str) or not 1 <= len(value) <= 256 or compact(value) != value or not value.isprintable():
                    raise ValueError
            if not re.fullmatch(r"Main|Alternate[1-9][0-9]?", case["offer"]):
                raise ValueError
        except (ValueError, UnicodeError):
            raise SubmissionStatusError("The local selector must identify the exact tender, supplier and offer.") from None
        return case

    def status(self, slot):
        case = self.selection(slot)
        digest = self.read(slot + ".sha256", 64)
        if not re.fullmatch(rb"[0-9a-f]{64}", digest):
            raise SubmissionStatusError("The capture does not contain a valid report digest.")
        raw = self.read(digest.decode("ascii") + ".html", LIMIT)
        if sha256(raw).hexdigest().encode("ascii") != digest:
            raise SubmissionStatusError("The retained report changed since capture.")
        state = outcome(raw, case)
        return {"state": state, "source": BAHRAIN_SOURCE, "events": [], "offer_binding": offer_binding(case)}

    def reference_binding(self, slot):
        try:
            return offer_binding(self.selection(slot))
        except SubmissionStatusError:
            raise ValueError("The archived Bahrain offer needs its original local selector.") from None
