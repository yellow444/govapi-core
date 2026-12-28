"""Read the CNMP award register and verify each lot against its public card."""
from contextlib import closing
from datetime import datetime
from hashlib import sha256
from html.parser import HTMLParser
from http.client import HTTPException, HTTPSConnection
import re

from adapters.submission_status import SubmissionStatusError
from public_case_watch import cnmp_snapshot

HOST = "marchespublics.gouv.dj"
BASE = f"https://{HOST}"
LIMIT = 512 * 1024
MAX_PAGES = 3


def binding(reference):
    if not re.fullmatch(r"[0-9]{5}", reference):
        raise ValueError("Use the five-digit CNMP reference, including leading zeroes.")
    return sha256(f"dj|cnmp|{reference}".encode()).hexdigest()


def _download(path):
    with closing(HTTPSConnection(HOST, timeout=15)) as conn:
        conn.request("GET", path, headers={"Accept": "text/html"})
        with conn.getresponse() as response:
            if response.status != 200 or response.headers.get_content_type() != "text/html":
                raise ValueError("Expected a CNMP page.")
            raw = response.read(LIMIT + 1)
    if len(raw) > LIMIT or not raw.rstrip().lower().endswith(b"</html>"):
        raise ValueError("Incomplete CNMP page.")
    return raw.decode("utf-8")


class _Page(HTMLParser):
    """Collect only register cells and the labelled fields on a procurement card."""
    def __init__(self, html):
        super().__init__()
        self.rows = []
        self.fields = {}
        self.links = set()
        self.captures = []
        self.row = None
        self.feed(html)
        self.close()
        if self.captures or self.row is not None:
            raise ValueError("Unclosed CNMP fields.")

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = attrs.get("class", "").split()
        if tag == "tr":
            self.row = {}
        if tag == "a":
            href = attrs.get("href", "")
            self.links.add(href)
            if self.row is not None:
                self.row.setdefault("href", []).append(href)
        key = next((name for name in classes if name in (
            "t-ref-chip", "t-nature-chip", "tender-ref-badge", "tender-status-chip", "attr-details-grid"
        )), None)
        if self.row is not None and not key:
            if tag == "td" or (tag == "span" and len(self.row.get("td", [])) == 1):
                key = tag
        if key:
            target = self.row if self.row is not None else self.fields
            self.captures.append((tag, target, key, []))
        elif any(t == tag for t, *_ in self.captures):
            self.captures.append((tag, None, None, []))

    def handle_data(self, data):
        for _, _, _, parts in self.captures:
            parts.append(data)

    def handle_endtag(self, tag):
        if self.captures and self.captures[-1][0] == tag:
            _, target, key, parts = self.captures.pop()
            if target is not None:
                target.setdefault(key, []).append(" ".join(" ".join(parts).split()))
        if tag == "tr" and self.row is not None:
            if "t-ref-chip" in self.row:
                self.rows.append(self.row)
            self.row = None


def _award(lot, supplier, amount, stamp):
    if not re.fullmatch(r"(?:[0-9]+|[0-9]{1,3}(?: [0-9]{3})+) DJF", amount):
        raise ValueError("Invalid CNMP amount.")
    if not re.fullmatch(r"[0-9]{2}/[0-9]{2}/[0-9]{4}", stamp):
        raise ValueError("Invalid CNMP date.")
    return {"lot": int(lot) if lot else None, "supplier": supplier, "currency": "DJF",
            "amount": int(amount[:-4].replace(" ", "")),
            "award_date": datetime.strptime(stamp, "%d/%m/%Y").date().isoformat()}


def _register(number):
    awards = []
    pages = set()
    for index in range(1, MAX_PAGES + 1):
        path = "/attribution" if index == 1 else f"/attribution?page={index}"
        listing = _Page(_download(path))
        if not listing.rows:
            raise ValueError("Empty CNMP register.")
        for row in listing.rows:
            if row["t-ref-chip"] != [f"N° {number}"]:
                continue
            url, = row["href"]
            if not re.fullmatch(BASE + r"/marche/cnmp-[a-z0-9]{1,32}", url):
                raise ValueError("Invalid CNMP card link.")
            pages.add(url.rsplit("/", 1)[1])
            _, company, amount, stamp = row["td"]
            supplier, = row["span"]
            if not company.startswith(supplier):
                raise ValueError("Unclear CNMP supplier.")
            lot = None
            if "t-nature-chip" in row:
                label, = row["t-nature-chip"]
                match = re.fullmatch(r"Lot N° ([0-9]+)", label)
                if not match:
                    raise ValueError("Unknown CNMP lot label.")
                lot = match[1]
            awards.append(_award(lot, supplier, amount, stamp))
        if (awards and listing.rows[-1]["t-ref-chip"] != [f"N° {number}"]) or (
                f"{BASE}/attribution?page={index + 1}" not in listing.links):
            page, = pages
            return page, awards
    raise ValueError("CNMP lookup exceeded the page limit.")


def _detail(number, page):
    fields = _Page(_download("/marche/" + page)).fields
    if [v for v in fields["tender-ref-badge"] if v.startswith("N° ")] != [f"N° {number}"]:
        raise ValueError("Mismatched CNMP reference.")
    status, = fields["tender-status-chip"]
    awards = []
    for grid in fields["attr-details-grid"]:
        match = re.fullmatch(
            r"(?:Lot concerné : ([0-9]+) )?Date d'attribution : (\S+) "
            r"Attributaire\(s\) Retenu\(s\) : (.+?) \([^()]+\) Montant Validé : (.+)", grid)
        if not match:
            raise ValueError("Incomplete CNMP lot.")
        lot, stamp, supplier, amount = match.groups()
        awards.append(_award(lot, supplier, amount, stamp))
    return status, awards


class DjiboutiProcurement:
    def status(self, reference):
        binding(reference)
        try:
            page, listed = _register(reference)
            status, lots = _detail(reference, page)
            if cnmp_snapshot(reference, page, status, listed) != cnmp_snapshot(reference, page, status, lots):
                raise ValueError("The CNMP register and card disagree.")
            return {"state": status, "number": reference, "page": page, "source_url": f"{BASE}/marche/{page}",
                    "lots": sorted(lots, key=lambda row: row["lot"] or 0), "events": []}
        except (OSError, HTTPException, ValueError, KeyError):
            raise SubmissionStatusError("Could not verify the CNMP procurement and all its awards.") from None
