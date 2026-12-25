"""Read a public PPDAA contract award by its canonical URL and bid number."""

from contextlib import closing
from datetime import datetime
from hashlib import sha256
from http.client import HTTPSConnection, HTTPException
import re

from adapters.submission_status import SubmissionStatusError
from public_case_watch import SS_SOURCE, ss_observation

HOST = "tenderportal.ppdaa.gov.ss"
LIMIT = 2 * 1024 * 1024


def selector(reference):
    url, bid = reference.split("|")
    match = re.fullmatch(r"https://tenderportal\.ppdaa\.gov\.ss/([1-9][0-9]{0,9})/contract_award/[a-z0-9-]{1,250}", url)
    if (not match or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9./_-]{0,99}", bid)
            or bid.lower() in ("null", "none", "n/a")):
        raise ValueError("Use the PPDAA contract URL and exact bid number separated by |.")
    return url, match[1], bid


def binding(reference):
    selector(reference)
    return sha256(f"ss|{reference}".encode()).hexdigest()


def download(url):
    with closing(HTTPSConnection(HOST, timeout=15)) as connection:
        connection.request("GET", url.removeprefix(f"https://{HOST}"), headers={"Accept": "text/html"})
        response = connection.getresponse()
        data = response.read(LIMIT + 1)
        if response.status != 200 or len(data) > LIMIT:
            raise ValueError("Unexpected PPDAA response.")
        return data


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
        matches = [tag for tag in page.select(".cat-wrap small, .when small")
                   if tag.get_text(" ", strip=True) == label]
        if len(matches) != 1:
            raise ValueError("Missing or repeated PPDAA field.")
        tag = matches[0]
        text = tag.parent.get_text(" ", strip=True).removeprefix(label)
        return " ".join(text.split())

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


class PPDAA:
    def status(self, reference):
        try:
            url, _, _ = selector(reference)
            result = contract(download(url), reference)
        except (HTTPException, OSError, ValueError, ImportError):
            raise SubmissionStatusError("Could not verify the PPDAA contract page.") from None
        return {**result, "events": [], "source": SS_SOURCE, "environment": "prod", "retrieval": "live"}
