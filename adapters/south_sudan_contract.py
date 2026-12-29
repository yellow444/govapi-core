"""Read public PPDAA contracts, tenders and provider registrations."""

from contextlib import closing
from datetime import datetime
from hashlib import sha256
from http.client import HTTPSConnection, HTTPException
import re

from adapters.submission_status import SubmissionStatusError
from public_case_watch import SS_PROVIDERS, SS_REGISTRATION, SS_SOURCE, SS_SUSPENDED, ss_observation

HOST = "tenderportal.ppdaa.gov.ss"
LIMIT = 2 * 1024 * 1024


def selector(reference):
    if len(reference) <= 64 and re.fullmatch(SS_REGISTRATION, reference):
        return "registration", reference, None
    is_bid = reference.startswith("bid|")
    target, bid = reference.removeprefix("bid|").split("|")
    if is_bid and not re.fullmatch(r"[1-9][0-9]{0,9}", target):
        raise ValueError("Use a numeric PPDAA tender ID.")
    match = (re.fullmatch(r"([1-9][0-9]{0,9})", target) or
             re.fullmatch(r"https://tenderportal\.ppdaa\.gov\.ss/([1-9][0-9]{0,9})/contract_award/[a-z0-9-]{1,250}", target))
    if (not match or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9./_-]{0,99}", bid)
            or bid.lower() in ("nil", "null", "none", "n/a")):
        raise ValueError("Use the PPDAA contract ID and exact bid number separated by |.")
    return target, match[1], bid


def registered_url(reference):
    from bs4 import BeautifulSoup

    target, record, bid = selector(reference)
    listing = f"https://{HOST}/awarded-contracts"
    for index in range(3):
        path = listing if not index else f"{listing}?page={index}"
        page = BeautifulSoup(download(path).decode("utf-8-sig"), "html.parser")
        if [link.get("href") for link in page.select('link[rel="canonical"]')] != [listing]:
            raise ValueError("Unexpected PPDAA register.")
        cards = [card for card in page.select("a.card-to[href]")
                 if card["href"].startswith(f"/{record}/contract_award/")]
        if cards:
            card, = cards
            url = f"https://{HOST}" + card["href"]
            selector(f"{url}|{bid}")
            labels = [" ".join(tag.get_text(" ", strip=True).split()) for tag in card.select(".cat-wrap span")]
            if (target not in (record, url) or
                    [label for label in labels if label.startswith("Bid Number:")] != [f"Bid Number: {bid}"]):
                raise ValueError("The PPDAA register does not match the selected contract.")
            return url
        if not page.select_one(f'a[href="?page={index + 1}"]'):
            break
    raise ValueError("The contract was not found within the first three PPDAA register pages.")


def binding(reference):
    selector(reference)
    return sha256(f"ss|{reference}".encode()).hexdigest()


def download(url, limit=LIMIT):
    with closing(HTTPSConnection(HOST, timeout=15)) as connection:
        connection.request("GET", url.removeprefix(f"https://{HOST}"), headers={"Accept": "text/html"})
        response = connection.getresponse()
        data = response.read(limit + 1)
        if response.status != 200 or len(data) > limit:
            raise ValueError("Unexpected PPDAA response.")
        return data


def publication_field(page, label):
    matches = [tag for tag in page.select(".cat-wrap small, .when small")
               if tag.get_text(" ", strip=True) == label]
    if len(matches) != 1:
        raise ValueError("Missing or repeated PPDAA field.")
    text = matches[0].parent.get_text(" ", strip=True).removeprefix(label)
    return " ".join(text.split())


def contract(raw, reference):
    from bs4 import BeautifulSoup

    url, record, bid = selector(reference)
    page = BeautifulSoup(raw.decode("utf-8-sig"), "html.parser")
    if [link.get("href") for link in page.select('link[rel="canonical"]')] != [url]:
        raise ValueError("Unexpected PPDAA record.")
    labels = [tag.get_text(" ", strip=True) for tag in page.select("small")]
    if [label for label in labels if label.startswith("BID NUMBER:")] != [f"BID NUMBER: {bid}"]:
        raise ValueError("Unexpected PPDAA bid number.")

    def field(label):
        return publication_field(page, label)

    amount, currency = field("Amount:").split()
    if not re.fullmatch(r"(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]{1,2})?", amount):
        raise ValueError("Invalid PPDAA amount.")
    whole, _, fraction = amount.replace(",", "").partition(".")
    amount = f"{int(whole)}.{fraction.ljust(2, '0')}"
    dates = [datetime.strptime(field(label), "%B %d, %Y").date().isoformat()
             for label in ("Date of Contract Award", "Date Signed")]
    value = "|".join([field("Status:"), amount, currency, field("Provider:"), *dates])
    details = ss_observation(value)
    return {"state": details["status"], "record_id": record, "bid_number": bid,
            "contract": details, "observation": value, "source_url": url}


def bid_listing(record):
    from bs4 import BeautifulSoup

    matches = []
    for stage in ("Current", "Closed"):
        listing = f"https://{HOST}/{stage.lower()}-bids"
        for index in range(5):
            path = listing if not index else f"{listing}?page={index}"
            page = BeautifulSoup(download(path).decode("utf-8-sig"), "html.parser")
            if [link.get("href") for link in page.select('link[rel="canonical"]')] != [listing]:
                raise ValueError("Unexpected PPDAA bid list.")
            cards = [card for card in page.select("a.card-to[href]")
                     if card["href"].startswith(f"/bid/{record}/")]
            if cards:
                card, = cards
                if not re.fullmatch(rf"/bid/{record}/[a-z0-9-]{{1,250}}", card["href"]):
                    raise ValueError("Invalid PPDAA bid link.")
                time, = card.select(".when time")
                deadline = datetime.strptime(time.get_text(strip=True), "%A, %B %d, %Y - %H:%M")
                matches.append((stage, f"https://{HOST}" + card["href"], deadline.strftime("%Y-%m-%dT%H%M")))
                break
            if not page.select_one(f'a[href="?page={index + 1}"]'):
                break
    match, = matches
    return match


def submission_deadline(text):
    """Only accept an explicit submission instruction, not a date in the work plan."""
    pattern = (r"\b(?:submit(?:ted)? (?:the )?(?:proposal|bid|offer)s?|"
               r"(?:proposal|bid|offer)s? (?:must|shall) be submitted|submission deadline)"
               r"(?:(?![.;] ).){0,160}?\bby (\d{1,2} [A-Za-z]+ \d{4}) at "
               r"(\d{1,2})(?::([0-9]{2}))? *(am|pm)\b")
    deadlines = set()
    for day, hour, minute, period in re.findall(pattern, " ".join(text.split()), re.I):
        if not 1 <= int(hour) <= 12:
            return None
        try:
            deadline = datetime.strptime(f"{day} {hour}:{minute or '00'} {period}", "%d %B %Y %I:%M %p")
        except ValueError:
            return None
        deadlines.add(deadline.strftime("%Y-%m-%dT%H%M"))
    return deadlines.pop() if len(deadlines) == 1 else None


def pdf_deadline(raw):
    from io import BytesIO
    from pypdf import PdfReader
    from pypdf.errors import PyPdfError

    try:
        reader = PdfReader(BytesIO(raw), strict=True)
        if reader.is_encrypted or not 1 <= len(reader.pages) <= 100:
            raise ValueError("Unsupported PPDAA document.")
        text = " ".join(page.extract_text() or "" for page in reader.pages)
    except (PyPdfError, KeyError, TypeError, IndexError, OverflowError) as exc:
        raise ValueError("Could not read the PPDAA document.") from exc
    if not text.strip():
        raise ValueError("No readable PPDAA document text.")
    return submission_deadline(text)


def bid_status(record, number):
    from bs4 import BeautifulSoup

    stage, url, listed = bid_listing(record)
    page = BeautifulSoup(download(url).decode("utf-8-sig"), "html.parser")
    if [link.get("href") for link in page.select('link[rel="canonical"]')] != [url]:
        raise ValueError("Unexpected PPDAA bid page.")
    numbers = [tag.get_text(" ", strip=True) for tag in page.select("small")
               if tag.get_text(strip=True).startswith("BID NUMBER:")]
    if numbers != [f"BID NUMBER: {number}"]:
        raise ValueError("Unexpected PPDAA bid number.")
    label, = [tag for tag in page.select(".when small.badge")
              if tag.get_text(strip=True) == "Submission Deadline"]
    heading, = label.parent.select("h4")
    date = datetime.strptime(heading.get_text(strip=True), "%B %d, %Y").date().isoformat()
    details = [publication_field(label.parent.parent, name) for name in ("Type:", "Method:", "Procuring Entity")]
    if any("|" in field for field in details):
        raise ValueError("Invalid PPDAA procurement details.")
    link, = page.select("a[download][href]")
    path = link["href"]
    if not re.fullmatch(r"/sites/default/files/[0-9]{4}-[0-9]{2}/(?:[A-Za-z0-9_.-]|%20){1,240}\.pdf", path, re.I):
        raise ValueError("Invalid PPDAA tender document link.")
    pdf_url = f"https://{HOST}" + path
    pdf = download(pdf_url, limit=8 * 1024 * 1024)
    if not pdf.startswith(b"%PDF-") or not pdf.rstrip().endswith(b"%%EOF"):
        raise ValueError("Incomplete PPDAA tender document.")
    value = "|".join(("bid", stage, listed, date, sha256(pdf).hexdigest()))
    submitted = pdf_deadline(pdf)
    if submitted:
        value += "|" + submitted
    value += "|details|" + "|".join(details)
    return {"state": stage, "record_id": record, "bid_number": number, "bid": ss_observation(value),
            "observation": value, "source_url": url, "pdf_url": pdf_url}


def provider_rows(url):
    from bs4 import BeautifulSoup

    expected = 0
    total = None
    for index in range(10):
        path = url if not index else f"{url}?page={index}"
        page = BeautifulSoup(download(path).decode("utf-8-sig"), "html.parser")
        if [link.get("href") for link in page.select('link[rel="canonical"]')] != [url]:
            raise ValueError("Unexpected PPDAA register.")
        tables = page.select("table")
        if not tables and not index and page.find(string=re.compile(r"^\s*No providers at the moment!\s*$")):
            return
        table, = tables
        headers = [" ".join(cell.stripped_strings) for cell in table.select("thead th")]
        if headers != ["Registered Name", "PPDAA Registration Number", "Category", "Eligibility Ceiliing",
                       "Contact", "Country", "Valid Until"]:
            raise ValueError("Unexpected PPDAA columns.")
        rows = table.select("tbody tr")
        counts = [re.fullmatch(r"Showing (\d+) - (\d+) of (\d+)", " ".join(tag.text.split()))
                  for tag in page.select("header") if tag.get_text(strip=True).startswith("Showing")]
        if counts:
            count, = counts
            if not count:
                raise ValueError("Invalid PPDAA page count.")
            start, end, size = map(int, count.groups())
            if (start != expected + 1 or end != expected + len(rows) or end > size
                    or (total is not None and total != size)):
                raise ValueError("Incomplete PPDAA register.")
            total = size
        elif index or page.select_one('a[href^="?page="]'):
            raise ValueError("Missing PPDAA pagination.")
        if not rows:
            raise ValueError("Missing PPDAA providers.")
        for row in rows:
            cells = [" ".join(cell.text.split()) for cell in row.find_all("td", recursive=False)]
            if len(cells) != 7:
                raise ValueError("Incomplete PPDAA provider row.")
            yield cells
        expected += len(rows)
        if total is None or expected == total:
            return
    raise ValueError("PPDAA register exceeds the page limit.")


def registration_status(number):
    matches = []
    for status, url in (("Active", SS_PROVIDERS), ("Suspended", SS_SUSPENDED)):
        for name, registration, category, ceiling, _, _, valid_until in provider_rows(url):
            if registration == number:
                matches.append((status, name, category, ceiling, valid_until))
    if len(matches) > 1:
        raise ValueError("Ambiguous PPDAA registration.")
    fields = matches[0] if matches else ("Unlisted", "", "", "", "")
    value = "|".join(("registration", number, *fields))
    return {"state": fields[0], "registration": ss_observation(value), "observation": value,
            "source_url": SS_SUSPENDED if fields[0] == "Suspended" else SS_PROVIDERS}


class PPDAA:
    def status(self, reference):
        try:
            target, record, number = selector(reference)
            if target == "registration":
                result = registration_status(record)
            elif reference.startswith("bid|"):
                result = bid_status(record, number)
            else:
                url = registered_url(reference)
                result = contract(download(url), f"{url}|{number}")
        except (HTTPException, OSError, ValueError, ImportError):
            raise SubmissionStatusError("Could not verify the PPDAA publication.") from None
        return {**result, "events": [], "source": SS_SOURCE, "environment": "prod", "retrieval": "live"}
