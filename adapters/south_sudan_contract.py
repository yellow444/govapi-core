"""Resolve a public PPDAA award by record ID and verify the bid on both pages."""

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
    target, bid = reference.split("|")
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
            url = registered_url(reference)
            result = contract(download(url), f"{url}|{selector(reference)[2]}")
        except (HTTPException, OSError, ValueError, ImportError):
            raise SubmissionStatusError("Could not verify the PPDAA contract page.") from None
        return {**result, "events": [], "source": SS_SOURCE, "environment": "prod", "retrieval": "live"}
