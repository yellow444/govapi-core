"""Read one DSAL written-consultation award from its published bilingual decision."""

from datetime import datetime
from hashlib import sha256
from io import BytesIO
import re

from adapters.public_decision_pdf import download_decision_pdf
from adapters.submission_status import SubmissionStatusError
from public_case_watch import MACAO_AWARD, MACAO_SOURCE


HOST = "www.dsal.gov.mo"
DIRECTORY = "/download/pdf/written_consultation/"
FILENAME = re.compile(r"([0-9]{8})_AD([0-9]{3})\.pdf")
HAN = r"[\u3400-\u9fff]"
HEADERS = ("序號", "N.º", "獲判給人名稱", "Nome do adjudicatário", "判給金額（澳門元）",
           "Valor de adjudicação (MOP)", "給付期限", "Prazo de adjudicação")
AMOUNT_AND_TERM = r" (?:[1-9][0-9]{0,2}(?:,[0-9]{3})*|[1-9][0-9]*)\.[0-9]{2} [1-9][0-9]* (?:日 dias|星期 semanas|個月 meses)"


def binding(reference):
    return sha256(f"mo|{reference}".encode()).hexdigest()


def decision(text, file_info, title, supplier):
    fail = "The selected DSAL decision did not match one corporate award."
    lines = [" ".join(line.split()) for line in text.splitlines() if line.strip()]
    if lines[:5] != ["勞工事務局", "Direcção dos Serviços para os Assuntos Laborais", "書面諮詢 - 判給結果",
                      "Consulta escrita - Resultado da adjudicação", "頁數 Página 1 / 1"]:
        raise SubmissionStatusError(fail)
    date_digits, number = file_info.groups()
    expected_reference = f"編號 N.º A.D. {number}/DSAL/{date_digits[:4]}"
    if len(lines) < 15 or lines[5] != expected_reference or not lines[6].startswith("項目名稱 Denominação do projecto"):
        raise SubmissionStatusError(fail)
    dates = [(i, line.removeprefix("判給日期 Data de adjudicação ")) for i, line in enumerate(lines)
             if line.startswith("判給日期 Data de adjudicação ")]
    if len(dates) != 1:
        raise SubmissionStatusError(fail)
    at, day = dates[0]
    try:
        issued = datetime.strptime(day, "%d/%m/%Y").date()
    except ValueError:
        raise SubmissionStatusError(fail) from None
    # The Chinese title may start on the label line. The Portuguese title follows on separate lines.
    names = lines[7:at]
    while names and re.search(HAN, names[0]):
        names = names[1:]
    row = lines[at+1:]
    if (issued.strftime("%Y%m%d") != date_digits or " ".join(names) != title or tuple(row[:8]) != HEADERS
            or len(row) != 12 or row[8] != "1" or not re.search(HAN, row[9]) or row[11] != "- 完 Fim -"
            or not re.fullmatch(re.escape(supplier) + AMOUNT_AND_TERM, row[10])):
        raise SubmissionStatusError(fail)
    return {"state": MACAO_AWARD, "source": MACAO_SOURCE, "decision_date": issued.isoformat(), "events": []}


class MacaoDsalAward:
    def status(self, reference):
        parts = reference.split("|")
        if len(parts) != 4:
            raise ValueError("Choose a DSAL PDF filename, SHA-256, project title and corporate awardee.")
        filename, digest, title, supplier = parts
        file_info = FILENAME.fullmatch(filename)
        if (not file_info or not re.fullmatch(r"[a-f0-9]{64}", digest)
                or not all(1 <= len(v) <= 800 and v.isprintable() and " ".join(v.split()) == v for v in (title, supplier))
                or not re.search(r"[\s,](?:LIMITADA|LDA\.?|S\.?A\.?)$", supplier, re.I)):
            raise ValueError("Choose one numbered DSAL award to a named company and its original document digest.")
        raw = download_decision_pdf(HOST, DIRECTORY + filename, "DSAL")
        if not raw.startswith(b"%PDF-") or sha256(raw).hexdigest() != digest:
            raise SubmissionStatusError("The selected official DSAL original has changed.")
        try:
            from pypdf import PdfReader
            from pypdf.errors import PyPdfError
        except ImportError:
            raise SubmissionStatusError("Install pypdf in the Core environment to read the DSAL decision.") from None
        try:
            doc = PdfReader(BytesIO(raw), strict=True)
            if doc.is_encrypted or len(doc.pages) != 1:
                raise ValueError
            text = doc.pages[0].extract_text()
        except (PyPdfError, ValueError, TypeError, KeyError, IndexError, OSError, NotImplementedError, RecursionError):
            raise SubmissionStatusError("Expected a readable single-page DSAL award decision.") from None
        return decision(text, file_info, title, supplier)
