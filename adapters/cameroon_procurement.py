"""Read the public ARMP journal for one tender and its single-lot awards."""

from contextlib import closing
from datetime import datetime
from hashlib import sha256
from http.client import HTTPSConnection, HTTPException
import re
from unicodedata import normalize
from urllib.parse import urlencode

from adapters.submission_status import SubmissionStatusError
from public_case_watch import CM_SOURCE, CM_URL, cm_observation

HOST = "www.armp.cm"
LIMIT = 4 * 1024 * 1024


def folded(text):
    return " ".join(normalize("NFKD", text).encode("ascii", "ignore").decode().casefold().split())


def selector(reference):
    number, buyer, subject = reference.split("|")
    if (not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9./_-]{2,99}", number)
            or not re.fullmatch(r"[A-Za-z0-9-]{2,32}", buyer)
            or not 8 <= len(folded(subject)) <= 150 or subject != " ".join(subject.split())):
        raise ValueError("Use the full tender number, buyer acronym and subject separated by |.")
    return number, buyer, subject


def binding(reference):
    selector(reference)
    return sha256(f"cm|{reference}".encode()).hexdigest()


def download(path):
    with closing(HTTPSConnection(HOST, timeout=35)) as connection:
        connection.request("GET", path, headers={"Accept": "text/html"})
        response = connection.getresponse()
        data = response.read(LIMIT + 1)
        if response.status != 200 or len(data) > LIMIT:
            raise ValueError("Unexpected ARMP response.")
        return data


def matches(text, number, buyer, subject):
    return (re.search(r"(?<![\w./-])" + re.escape(number) + r"(?![\w./-])", text, re.I)
            and re.search(r"\b" + re.escape(buyer) + r"\b", text, re.I)
            and folded(subject) in folded(text))


def publications(page, reference):
    number, buyer, subject = selector(reference)
    journal, = page.select("#tout_les_avis")
    pager, = page.select("#my_pagination")
    if pager.get_text(strip=True) or pager.select("a"):
        raise ValueError("The ARMP result set spans multiple pages.")
    found = {}
    for row in journal.find_all("li", recursive=False):
        link, = row.select('a[href^="/details?"]')
        match = re.fullmatch(r"/details\?type_publication=(AO|COMM)&id_publication=([1-9][0-9]{0,11})",
                             link["href"])
        text = " ".join(row.get_text(" ", strip=True).split())
        if not matches(text, number, buyer, subject):
            continue
        if not match or not re.search(r"MO/AC:\s*" + re.escape(buyer) + r"\s+Type:", text, re.I):
            raise ValueError("Unexpected ARMP publication or buyer.")
        kind, identifier = match.groups()
        published, = re.findall(r"Publié le\s*:\s*(\d{2}-\d{2}-\d{4})", text)
        day = datetime.strptime(published, "%d-%m-%Y").date().isoformat()
        key = kind, identifier
        if key in found and found[key] != day:
            raise ValueError("Conflicting ARMP publication dates.")
        found[key] = day
    if sum(kind == "AO" for kind, _ in found) != 1 or len(found) > 10:
        raise ValueError("Expected one invitation and up to nine decisions.")
    return found


def read_publication(page, kind, identifier, reference):
    heading, = page.select(".inner-body .entete_avis")
    title = " ".join(heading.get_text(" ", strip=True).split())
    if not matches(title, *selector(reference)):
        raise ValueError("ARMP publication does not match the tender.")
    path = f"/0903_publications_dl?type_publication={kind}&id_publication={identifier}"
    if not page.select_one(f'.inner-body a[href$="{path}"]'):
        raise ValueError("Unexpected ARMP publication identifier.")
    if kind == "AO":
        if "avis d" not in folded(title) or "offres" not in folded(title):
            raise ValueError("Expected an ARMP invitation.")
        return
    if "portant attribution du marche" not in folded(title):
        raise ValueError("Expected an explicit award decision.")
    tables = [table for table in page.select(".inner-body table")
              if "montant corrige ttc en fcfa" in folded(table.get_text(" ", strip=True))]
    table, = tables
    header, row = [[c.get_text(" ", strip=True) for c in tr.select("th,td")]
                   for tr in table.select("tr")]
    columns = [folded(c) for c in header]
    if (len(row) != len(columns) or len(set(columns)) != len(columns)
            or folded(row[columns.index("no lot")]) != "unique"):
        raise ValueError("Expected one ARMP lot.")
    supplier = " ".join(row[columns.index("nom et adresse")].split())
    amount = " ".join(row[columns.index("montant corrige ttc en fcfa")].split())
    if not re.fullmatch(r"[0-9]+|[0-9]{1,3}(?: [0-9]{3})+", amount):
        raise ValueError("Invalid corrected ARMP total.")
    return supplier, amount.replace(" ", "")


class ARMP:
    def status(self, reference):
        try:
            from bs4 import BeautifulSoup

            number, buyer, subject = selector(reference)
            query = "/recherche_avancee?" + urlencode({"mots_cles": number})
            journal = BeautifulSoup(download(query).decode("utf-8-sig"), "html.parser")
            found = publications(journal, reference)
            decisions = []
            for (kind, identifier), day in sorted(found.items(), key=lambda item: int(item[0][1])):
                path = f"/details?id_publication={identifier}&type_publication={kind}"
                page = BeautifulSoup(download(path).decode("utf-8-sig"), "html.parser")
                award = read_publication(page, kind, identifier, reference)
                if kind == "AO":
                    invitation = identifier
                else:
                    decisions.append("~".join((identifier, day, *award)))
            value = "|".join([invitation, *decisions])
            result = cm_observation(value)
        except (HTTPException, OSError, ValueError, ImportError) as error:
            raise SubmissionStatusError("Could not verify the ARMP tender publications.") from error
        return {**result, "state": result["status"], "tender_number": number, "buyer": buyer,
                "observation": value, "source_url": CM_URL, "source": CM_SOURCE,
                "environment": "prod", "retrieval": "live", "events": []}
