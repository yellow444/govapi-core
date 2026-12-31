"""Read a single public La Gaceta publication by registration number."""

from contextlib import closing
from datetime import datetime
from hashlib import sha256
from http.client import HTTPSConnection, HTTPException
import re
from urllib.parse import unquote
import zlib

from adapters.submission_status import SubmissionStatusError
from public_case_watch import NI_SOURCE, NI_URL, ni_observation, ni_publication

HEADERS = ("N° Registro", "Fecha de Ingreso", "Tipo Trámite", "Entidad", "N° Gaceta",
           "Enlace", "Fecha Publicación", "Fe de Errata", "Estado")


def selector(reference):
    if not re.fullmatch(r"[0-9]{4}-[A-Z]{1,5}[0-9]{1,10}", reference):
        raise ValueError("Use the full La Gaceta registration number.")
    return reference


def binding(reference):
    return sha256(f"ni|{selector(reference)}".encode()).hexdigest()


def fetch_page(path):
    limit = 1024 * 1024
    with closing(HTTPSConnection("www.lagaceta.gob.ni", timeout=90)) as connection:
        connection.request("GET", path, headers={"User-Agent": "GovAPI-Core/1.0",
                                                 "Accept": "text/html", "Accept-Encoding": "gzip"})
        with connection.getresponse() as response:
            if response.status != 200 or response.headers.get_content_type() != "text/html":
                raise ValueError("Unexpected response.")
            coding = response.getheader("Content-Encoding", "identity").lower()
            html = response.read(limit + 1)
    if len(html) > limit:
        raise ValueError("Response too large.")
    if coding == "gzip":
        decoder = zlib.decompressobj(31)
        html = decoder.decompress(html, limit + 1)
        if len(html) > limit or not decoder.eof or decoder.unused_data:
            raise ValueError("Invalid compressed response.")
    elif coding != "identity":
        raise ValueError("Unsupported response encoding.")
    return html


def edition(html):
    from bs4 import BeautifulSoup

    page = BeautifulSoup(html, "html.parser")
    links = page.select("h3 a[href^='/la-gaceta-no-']")
    if len(links) != 1:
        raise ValueError("Expected one linked edition.")
    link = links[0]
    title = re.fullmatch(r"La Gaceta - No\. ([1-9][0-9]{0,7}) .+", " ".join(link.stripped_strings))
    dates = link.parent.find_next_siblings("p", class_="author")
    if not title or len(dates) != 1 or not link["href"].startswith(f"/la-gaceta-no-{title[1]}-"):
        raise ValueError("Ambiguous edition details.")
    return title[1], datetime.strptime(dates[0].get_text(strip=True), "%d/%m/%Y").date().isoformat()


def publication(html, reference, read_edition):
    from bs4 import BeautifulSoup

    tables = BeautifulSoup(html, "html.parser").select("table#consultaResultadosTable")
    if len(tables) != 1:
        raise ValueError("Expected one results table.")
    table = tables[0]
    headers = tuple(" ".join(cell.stripped_strings) for cell in table.select("thead th"))
    if headers != HEADERS:
        raise ValueError("Unexpected results columns.")
    matches = []
    for row in table.select("tbody tr.consulta-row"):
        cells = row.find_all("td", recursive=False)
        if len(cells) != len(HEADERS):
            raise ValueError("Invalid publication row.")
        if cells[0].get_text(strip=True) == reference:
            matches.append(cells)
    if len(matches) != 1:
        raise ValueError("Expected one exact registration match.")
    cells = matches[0]
    day = datetime.strptime(cells[6].get_text(strip=True), "%d/%m/%Y").date().isoformat()
    errata = " ".join(cells[7].stripped_strings)
    if errata != "-":
        correction = re.fullmatch(r"N° Gaceta:\s*([0-9]+)\s*Fecha:\s*([0-9/]+)?", errata)
        if not correction:
            raise ValueError("Invalid correction details.")
        errata = correction[1]
        if correction[2]:
            errata += "/" + datetime.strptime(correction[2], "%d/%m/%Y").date().isoformat()
    intake = datetime.strptime(cells[1].get_text(strip=True), "%d/%m/%Y").date().isoformat()
    procedure = " ".join(cells[2].get_text(" ", strip=True).split())
    links = cells[5].select("a[href]")
    if len(links) != 1:
        raise ValueError("Expected one edition link.")
    path = links[0]["href"]
    match = re.fullmatch(r"/ediciones\?search=([0-9]{2}%2F[0-9]{2}%2F[0-9]{4})", path)
    if not match:
        raise ValueError("Invalid edition link.")
    datetime.strptime(unquote(match[1]), "%d/%m/%Y")
    edition_issue, edition_date = edition(read_edition(path))
    value = ni_publication(cells[8].get_text(strip=True), cells[4].get_text(strip=True),
                           day, errata, intake, procedure, edition_issue, edition_date)
    return value, ni_observation(value)


class LaGaceta:
    def status(self, reference):
        reference = selector(reference)
        try:
            html = fetch_page(f"/consultas?t=1&search={reference}")
            value, observation = publication(html, reference, fetch_page)
        except (OSError, HTTPException, ValueError, ImportError, zlib.error) as exc:
            raise SubmissionStatusError("Could not verify a unique La Gaceta publication.") from exc
        return {"state": observation["status"], "publication": value, "events": [],
                "source": NI_SOURCE, "source_url": NI_URL, "environment": "prod", "retrieval": "live",
                **{key: val for key, val in observation.items() if key != "status"}}
