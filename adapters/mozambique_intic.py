"""Read the licensed cloud-provider table linked by Mozambique's ICT regulator."""
from http.client import HTTPException, HTTPSConnection
from hashlib import sha256
from io import BytesIO
import re
from urllib.parse import urljoin

from adapters.submission_status import SubmissionStatusError
from public_case_watch import MZ_SOURCE as SOURCE, MZ_STATE as STATE


HOST = "intic.gov.mz"
INDEX = "/registo-e-licenciamento/"
INDEX_URL = f"https://{HOST}{INDEX}"
DOCUMENT = re.compile(
    r"https://intic\.gov\.mz(/wp-content/uploads/[0-9]{4}/(?:0[1-9]|1[0-2])/"
    r"Lista-de-Provedores-de-Servicos-de-Computacao-Nuvem-Licenciados(?:-[0-9]+|_Dezembro)?\.pdf)"
)
LINK_TEXT = "Lista de Provedores de Servicos de Computacao Nuvem Licenciados"
HEADING = "Autoridade Reguladora de TIC Lista de Provedores de Serviços de Computação em Nuvem Licenciados"
COLUMNS = ["Nº", "Nome da Entidade", "Tipo de Serviço", "Categoria"]
SERVICE = "Provedor de Serviços de Computação em Nuvem"
CATEGORY = "Avançada"
MONTHS = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()
FAIL = "The INTIC edition or selected cloud provider could not be confirmed."


def entity_name(reference):
    service, separator, name = reference.partition("|")
    if (service != "cloud" or not separator or not 1 <= len(name) <= 200 or "|" in name
            or not name.isprintable() or name != " ".join(name.split())):
        raise ValueError("Choose the complete legal name shown in the cloud provider table.")
    return name


def fetch(path, mime, limit):
    connection = HTTPSConnection(HOST, timeout=15)
    try:
        connection.request("GET", path, headers={"Accept": mime})
        with connection.getresponse() as response:
            if response.status != 200 or response.headers.get_content_type() != mime:
                raise SubmissionStatusError("INTIC did not return the expected public document.")
            body = response.read(limit + 1)
            if len(body) > limit:
                raise SubmissionStatusError("The INTIC document exceeds the read limit.")
            return body
    except (OSError, HTTPException):
        raise SubmissionStatusError("Could not read the INTIC register.") from None
    finally:
        connection.close()


def document_path(html):
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        raise SubmissionStatusError("Install beautifulsoup4 in the Core environment.") from None
    page = BeautifulSoup(html, "html.parser")
    links = {urljoin(INDEX_URL, a["href"]) for a in page.select(".event-body a[href]")
             if " ".join(a.stripped_strings) == LINK_TEXT}
    if len(links) != 1 or not (match := DOCUMENT.fullmatch(links.pop())):
        raise SubmissionStatusError(FAIL)
    return match[1]


def binding(reference):
    return sha256(f"mz|cloud|{entity_name(reference)}".encode()).hexdigest()


def verify_table(heading, footer, rows, name):
    lines = footer.splitlines()
    stamp = re.fullmatch(r"Maputo, (\w+) de ([0-9]{4})", lines[0].strip()) if lines else None
    if (" ".join(heading.split()) != HEADING or not stamp or stamp[1].casefold() not in MONTHS
            or not rows or rows[0] not in (COLUMNS, COLUMNS + ["Localização"]) or len(rows) < 2):
        raise SubmissionStatusError(FAIL)
    seen = set()
    matches = []
    for number, row in enumerate(rows[1:], 1):
        if len(row) != len(rows[0]) or any(not isinstance(cell, str) or not cell.strip() for cell in row):
            raise SubmissionStatusError(FAIL)
        ordinal, entity, service, category, *places = (" ".join(cell.split()) for cell in row)
        location = places[0] if places else None
        if ordinal != str(number) or (entity, location) in seen or service != SERVICE:
            raise SubmissionStatusError(FAIL)
        seen.add((entity, location))
        if entity == name:
            matches.append({"category": category, "location": location})
    if not matches:
        raise SubmissionStatusError(FAIL)
    month = f"{stamp[2]}-{MONTHS.index(stamp[1].casefold()) + 1:02d}"
    return month, sorted(matches, key=lambda row: row["location"] or "")


def edition_for(raw, name):
    try:
        import pdfplumber
        from pdfplumber.utils.exceptions import PdfminerException
        from pdfminer.psexceptions import PSException
    except ImportError:
        raise SubmissionStatusError("Install pdfplumber in the Core environment.") from None
    try:
        with pdfplumber.open(BytesIO(raw)) as document:
            if len(document.pages) != 1:
                raise SubmissionStatusError(FAIL)
            page = document.pages[0]
            tables = page.find_tables()
            if len(tables) != 1:
                raise SubmissionStatusError(FAIL)
            table = tables[0]
            _, top, _, bottom = table.bbox
            heading = page.crop((0, 0, page.width, top)).extract_text()
            footer = page.crop((0, bottom, page.width, page.height)).extract_text()
            return verify_table(heading, footer, table.extract(), name)
    except (PdfminerException, PSException, ValueError, OSError, IndexError, TypeError):
        raise SubmissionStatusError(FAIL) from None


class CloudRegister:
    def status(self, reference):
        name = entity_name(reference)
        path = document_path(fetch(INDEX, "text/html", 1024 * 1024))
        month, rows = edition_for(fetch(path, "application/pdf", 3 * 1024 * 1024), name)
        categories = {row["category"] for row in rows}
        return {"state": STATE, "licence_category": rows[0]["category"] if len(categories) == 1 else None,
                "licence_rows": rows, "register_edition": month,
                "source": SOURCE, "source_url": f"https://{HOST}{path}", "retrieval": "live", "events": []}
