"""Read one issued ECAS certificate from the Ministry's public conformity register."""

from contextlib import closing
from datetime import datetime
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
import re
from urllib.parse import urlencode

from adapters.submission_status import SubmissionStatusError
from public_case_watch import ECAS_ISSUED, ECAS_SOURCE


HOST = "moiat.gov.ae"
PATH = "/en/open-data/product-conformity-data"
LIMIT = 2 * 1024 * 1024


def selector(reference):
    parts = reference.split("|")
    if len(parts) != 3:
        raise ValueError("Choose the certificate number, registered organization and product type.")
    number, organization, product = parts
    if (not re.fullmatch(r"[0-9A-Z][0-9A-Z./-]{5,99}", number)
            or any(not value or len(value) > 500 or not value.isprintable() or value != " ".join(value.split())
                   for value in (organization, product))):
        raise ValueError("Use the complete ECAS number and the two labels from the Ministry register.")
    return number, organization, product


def certificate_binding(reference):
    selector(reference)
    return sha256(f"ae|{reference}".encode()).hexdigest()


def fetch(number):
    query = urlencode({"certificatetypeid": "1", "search": number})
    try:
        with closing(HTTPSConnection(HOST, timeout=20)) as connection:
            connection.request("GET", f"{PATH}?{query}", headers={"Accept": "text/html", "User-Agent": "GovAPI/1.0"})
            with connection.getresponse() as response:
                if response.status != 200 or response.headers.get_content_type() != "text/html":
                    raise SubmissionStatusError("The Ministry certificate search did not return its public page.")
                raw = response.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise SubmissionStatusError("The Ministry certificate search exceeded its response limit.")
        return raw.decode("utf-8-sig")
    except (UnicodeError, HTTPException, OSError):
        raise SubmissionStatusError("The Ministry certificate search could not be read.") from None


def words(node):
    return " ".join(node.get_text(" ", strip=True).split())


def printed_day(value):
    if not re.fullmatch(r"[0-9]{2}/[0-9]{2}/[0-9]{4}", value):
        raise ValueError
    return datetime.strptime(value, "%d/%m/%Y").date()


def read_page(html, number, organization, product):
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        raise SubmissionStatusError("Install beautifulsoup4 in the Core environment.") from None
    soup = BeautifulSoup(html, "html.parser")
    title = "Product Conformity Data"
    listings = soup.select("#product-conformity-tabs > #services-directory-1")
    if (soup.title is None or words(soup.title) != title or [words(node) for node in soup.select("h1")] != [title]
            or len(listings) != 1):
        raise SubmissionStatusError("Expected the Ministry Product Conformity Data results page.")
    cards = listings[0].find_all("div", recursive=False)
    if (len(cards) != 1 or [words(h) for h in cards[0].find_all("h5", recursive=False)] != ["ECAS"]
            or any(node.get("href", "#") != "#" for node in soup.select('a[aria-label="Next Page"], a[aria-label="Last Page"]'))):
        raise SubmissionStatusError("The search must return a single ECAS certificate card.")
    fields = {}
    for label in cards[0].select("ul > li h6"):
        field = words(label)
        nodes = label.parent.find_all("p", recursive=False)
        if field in fields or len(nodes) != 1:
            raise SubmissionStatusError("The certificate has an ambiguous field.")
        fields[field] = words(nodes[0])
    if (fields.get("Certificate Number"), fields.get("Organization Name"), fields.get("Product Type")) != (number, organization, product):
        raise SubmissionStatusError("The published certificate does not match the selected number, organization and product type.")
    try:
        issued = printed_day(fields["Issue Date"])
        expires = printed_day(fields["Expiry Date"])
        if expires < issued:
            raise ValueError
    except (KeyError, ValueError):
        raise SubmissionStatusError("The certificate has missing or inconsistent issue and expiry dates.") from None
    return {"state": ECAS_ISSUED, "source": ECAS_SOURCE, "certificate_issued_date": issued.isoformat(),
            "certificate_expiry_date": expires.isoformat(), "events": []}


class EmiratesConformity:
    def status(self, reference):
        number, organization, product = selector(reference)
        return read_page(fetch(number), number, organization, product)
