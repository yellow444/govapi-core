"""Read a single public La Gaceta publication by registration number."""

from contextlib import closing
from datetime import datetime
from hashlib import sha256
from http.client import HTTPSConnection, HTTPException
import re

from adapters.submission_status import SubmissionStatusError
from public_case_watch import NI_SOURCE, NI_URL, ni_observation

HEADERS = ("N° Registro", "Fecha de Ingreso", "Tipo Trámite", "Entidad", "N° Gaceta",
           "Enlace", "Fecha Publicación", "Fe de Errata", "Estado")


def selector(reference):
    if not re.fullmatch(r"[0-9]{4}-[A-Z]{1,5}[0-9]{1,10}", reference):
        raise ValueError("Use the full La Gaceta registration number.")
    return reference


def binding(reference):
    return sha256(f"ni|{selector(reference)}".encode()).hexdigest()


def publication(html, reference):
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
    value = ".".join((cells[8].get_text(strip=True), cells[4].get_text(strip=True),
                      day, errata))
    return value, ni_observation(value)


class LaGaceta:
    def status(self, reference):
        reference = selector(reference)
        try:
            with closing(HTTPSConnection("www.lagaceta.gob.ni", timeout=90)) as connection:
                connection.request("GET", f"/consultas?t=1&search={reference}", headers={"User-Agent": "GovAPI-Core/1.0"})
                response = connection.getresponse()
                if response.status != 200 or response.headers.get_content_type() != "text/html":
                    raise ValueError("Unexpected response.")
                html = response.read(1024 * 1024 + 1)
                if len(html) > 1024 * 1024:
                    raise ValueError("Response too large.")
            value, observation = publication(html, reference)
        except (OSError, HTTPException, ValueError, ImportError) as exc:
            raise SubmissionStatusError("Could not verify a unique La Gaceta publication.") from exc
        return {"state": observation["status"], "publication": value, "events": [],
                "source": NI_SOURCE, "source_url": NI_URL, "environment": "prod", "retrieval": "live",
                "issue": observation["issue"], "publication_date": observation["publication_date"],
                "errata": observation["errata"]}
