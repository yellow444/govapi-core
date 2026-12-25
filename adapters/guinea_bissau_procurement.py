"""Read the 2025 DGCP procurement and contract registers by exact process number."""

from contextlib import closing
from datetime import datetime
from hashlib import sha256
from http.client import HTTPSConnection, HTTPException
from io import BytesIO
import re

from adapters.submission_status import SubmissionStatusError
from public_case_watch import GW_SOURCE, GW_URL, gw_observation

CONTRACT_URL = "https://dgcp.mef.gw/concursos/contratos-lancados"
AWARDS = "/concursos/concursos-lancados/64-lista-dos-concursos-janeiro-a-dezembro-de-2025/file"
CONTRACTS = "/concursos/contratos-lancados/62-contratos-janeiro-a-dezembro-de-2025/file"
LIMIT = 2 * 1024 * 1024


def selector(reference):
    if not re.fullmatch(r"[0-9]{4}/[A-Z0-9-]{1,32}/[A-Z0-9-]{1,20}/2025", reference):
        raise ValueError("Use the full 2025 DGCP process number.")
    return reference


def binding(reference):
    return sha256(f"gw|{selector(reference)}".encode()).hexdigest()


def download(path):
    with closing(HTTPSConnection("dgcp.mef.gw", timeout=25)) as connection:
        connection.request("GET", path, headers={"Accept": "application/pdf"})
        response = connection.getresponse()
        data = response.read(LIMIT + 1)
        if response.status != 200 or len(data) > LIMIT or not data.startswith(b"%PDF-"):
            raise ValueError("Unexpected DGCP response.")
        return data


def lookup(pages, reference, contracts=False):
    label = "Número de Concurso:" if contracts else "Numero de Processo:"
    match = None
    total = 0
    index = 0
    for index, text in enumerate(pages, 1):
        footer = re.search(r"Page (\d+) of (\d+)$", text.strip())
        rows = text.split(label)[1:]
        if (not footer or int(footer[1]) != index or not rows
                or len(rows) != text.count("Entidade Adjudicada:")
                or (total and int(footer[2]) != total)):
            raise ValueError("Incomplete DGCP register.")
        total = int(footer[2])
        for row in rows:
            header = row.splitlines()[0].split() if row else []
            if len(header) < 2 or "/" not in header[0]:
                raise ValueError("Unexpected DGCP row.")
            if header[0] == reference:
                if match is not None:
                    raise ValueError("Duplicate DGCP process.")
                match = row
    if index != total or not total:
        raise ValueError("Missing DGCP pages.")
    return match


def read_register(path, reference):
    import pdfplumber

    with pdfplumber.open(BytesIO(download(path))) as pdf:
        def page_text():
            for page in pdf.pages:
                text = page.extract_text()
                page.close()
                yield text

        return lookup(page_text(), reference, path == CONTRACTS)


def field(row, pattern):
    matches = re.findall(pattern, row, re.MULTILINE)
    if len(matches) != 1:
        raise ValueError("Missing or ambiguous DGCP field.")
    return matches[0].strip()


def amount(row, label):
    value = field(row, label + r": *([0-9]{1,3}(?:\.[0-9]{3})*|[0-9]+) +FCFA\b")
    return value.replace(".", "")


def supplier(row, end):
    return field(row, r"^Entidade Adjudicada: *(.+?) +" + end)


def contract_date(row, label):
    day, month, year = field(row, label + r": *(\d{2}-[a-z]{3}-\d{4})\b").split("-")
    months = "jan fev mar abr mai jun jul ago set out nov dez".split()
    return datetime(int(year), months.index(month) + 1, int(day)).date().isoformat()


def procurement(award, contract):
    if award is None:
        raise ValueError("Missing DGCP award.")
    name = supplier(award, "Valor Adjudicado:")
    total = amount(award, "Valor Adjudicado")
    opened = field(award, r"Data de Abertura de Proposta: *(\d{2}/\d{2}/\d{4})$")
    registered = field(award, r"Data de Registo: *(\d{2}/\d{2}/\d{4})$")
    details = [total, datetime.strptime(opened, "%d/%m/%Y").date().isoformat(),
               datetime.strptime(registered, "%d/%m/%Y").date().isoformat(),
               sha256(name.encode()).hexdigest()]
    stage = "award"
    signed = None
    if contract is not None:
        if supplier(contract, "NIF:") != name or amount(contract, "Valor Adjudicado") != total:
            raise ValueError("Conflicting DGCP records.")
        stage = "contract"
        signed = {"number": field(contract, r"Número de Contrato: *(\S+)$"),
                  "date": contract_date(contract, "Data do Contrato"),
                  "visa_date": contract_date(contract, "Data do Visto DGCP"),
                  "amount_fcfa": amount(contract, "Valor do Contrato")}
        details.extend(signed.values())
    value = ".".join([stage, *details])
    result = gw_observation(value)
    return {"state": result["status"], "procurement": value, "contract": signed,
            "award": {"supplier": name, "amount_fcfa": total, "opening_date": result["opening_date"],
                      "registration_date": result["registration_date"]}}


class DGCP:
    def status(self, reference):
        try:
            from pdfminer.psexceptions import PSException
            from pdfplumber.utils.exceptions import PdfminerException
        except ImportError:
            raise SubmissionStatusError("Install pdfplumber in the Core environment.") from None

        try:
            selector(reference)
            award = read_register(AWARDS, reference)
            contract = read_register(CONTRACTS, reference)
            result = procurement(award, contract)
        except (HTTPException, OSError, ValueError, PSException, PdfminerException, IndexError, KeyError, TypeError):
            raise SubmissionStatusError("Could not verify the 2025 DGCP registers.") from None
        return {**result, "events": [], "source": GW_SOURCE, "source_url": GW_URL,
                "contract_source_url": CONTRACT_URL, "environment": "prod", "retrieval": "live"}
