"""Match an explicit CDPC merger-notification order to one published expediente and PDF."""

import hashlib
from html.parser import HTMLParser
from http.client import HTTPException, HTTPSConnection
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import unicodedata
from urllib.parse import unquote, urlsplit

from adapters.public_register_http import fetch_official_document, system_curl
from adapters.submission_status import SubmissionStatusError
from public_case_watch import HONDURAS_ACK


HOST = "cdpc.hn"
INDEX = "/index.php?rest_route=/wp/v2/pages/2282&_fields=id,link,content.rendered"
CASE = re.compile(r"[1-9][0-9]{0,3}-NC-[0-9]{1,2}-20[0-9]{2}")
OFFICIAL_CASE = re.compile(r"\bEXPEDIENTE ADMINISTRATIVO NUMERO\s*[:.]?\s*"
                           r"([0-9]{1,4}\s*-\s*NC\s*-\s*[0-9]{1,2}\s*-\s*20[0-9]{2})\b")
ORDER = "RESUELVE PRIMERO TENER POR NOTIFICADA LA OPERACION DE CONCENTRACION ECONOMICA"
SOURCE = "Comisión para la Defensa y Promoción de la Competencia · Honduras"
PDF_LIMIT = 8 * 1024 * 1024


def normalized(text):
    letters = unicodedata.normalize("NFKD", text.upper())
    return " ".join("".join(c for c in letters if not unicodedata.combining(c)).split())


def parse_reference(reference):
    case, _, link = reference.partition("|")
    url = urlsplit(link)
    path = re.fullmatch(r"/wp-content/uploads/20[0-9]{2}/(?:0[1-9]|1[0-2])/([^/]+\.pdf)", url.path, re.I)
    if (not CASE.fullmatch(case) or url.scheme != "https" or url.netloc != HOST or url.query or url.fragment
            or not link.isascii() or any(ord(c) < 33 or ord(c) > 126 for c in link)
            or not path or not re.fullmatch(r"(?:[A-Za-z0-9._~()!,'-]|%[0-9A-Fa-f]{2})+", path[1])
            or re.search(r"[/\\\x00-\x1f\x7f]", unquote(path[1]))):
        raise ValueError("Configure the full CDPC expediente and the official original PDF link.")
    return case, link


class Register(HTMLParser):
    """Read two headings belonging to the same row of an annual merger decisions group."""

    def __init__(self, case, link):
        super().__init__()
        self.expected = [(False, case), (True, link)]
        self.matches = 0
        self.in_details = False
        self.summary = None
        self.year = False
        self.depth = 0
        self.row = []
        self.heading = None
        self.links = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "details":
            self.in_details = True
            self.year = False
        if self.in_details and tag == "summary":
            self.summary = []
        if not self.year:
            return
        if tag == "div":
            if self.depth:
                self.depth += 1
            elif "uagb-columns__inner-wrap" in (attrs.get("class") or "").split():
                self.depth = 1
                self.row = []
        if self.depth and tag == "h6":
            self.heading = []
            self.links = []
        if self.heading is not None and tag == "a":
            self.links.append(attrs.get("href", ""))

    def handle_data(self, data):
        if self.summary is not None:
            self.summary.append(data)
        if self.heading is not None:
            self.heading.append(data)

    def handle_endtag(self, tag):
        if tag == "summary" and self.summary is not None:
            self.year = bool(re.fullmatch(r"RESOLUCION CONCENTRACIONES ECONOMICAS 20[0-9]{2}",
                                          normalized("".join(self.summary))))
            self.summary = None
        if tag == "h6" and self.heading is not None:
            title = " ".join("".join(self.heading).split())
            if title:
                self.row.extend([(True, link) for link in self.links] if self.links else [(False, title)])
            self.heading = None
        if tag == "div" and self.depth:
            self.depth -= 1
            if self.depth == 0 and sorted(self.row) == self.expected:
                self.matches += 1
        if tag == "details":
            self.year = False
            self.in_details = False


def check_index(document, case, link):
    try:
        data = json.loads(document)
        if data["id"] != 2282 or not isinstance(data["content"]["rendered"], str):
            raise ValueError
        parser = Register(case, link)
        parser.feed(data["content"]["rendered"])
        parser.close()
    except (KeyError, TypeError, ValueError):
        raise SubmissionStatusError("The CDPC catalogue has an unrecognized format.") from None
    if parser.matches != 1 or parser.in_details or parser.depth:
        raise SubmissionStatusError("The CDPC register must match exactly one case and original document.")


def download(path, media_type, limit):
    if curl := system_curl():
        return fetch_official_document(curl, f"https://{HOST}{path}", limit, "CDPC", media_type)
    connection = HTTPSConnection(HOST, timeout=8)
    try:
        connection.request("GET", path, headers={"Accept": media_type, "User-Agent": "GovAPI-Core/1"})
        response = connection.getresponse()
        if response.status != 200 or response.headers.get_content_type() != media_type:
            raise SubmissionStatusError("The CDPC source did not return the expected document.")
        raw = response.read(limit + 1)
        if len(raw) > limit:
            raise SubmissionStatusError("The CDPC source exceeded its read limit.")
        return raw
    except (OSError, HTTPException):
        raise SubmissionStatusError("The CDPC source could not be read.") from None
    finally:
        connection.close()


def run_local(command, timeout):
    try:
        result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True,
                                timeout=timeout, env=dict(os.environ, LC_ALL="C", OMP_THREAD_LIMIT="1"),
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.SubprocessError):
        raise SubmissionStatusError("The local Poppler or Spanish Tesseract reader is unavailable.") from None
    return result.stdout


def read_page(pdf, page):
    output = pdf.parent / "page"
    run_local(["pdftoppm", "-q", "-f", str(page), "-l", str(page), "-singlefile", "-gray",
               "-scale-to", "1900", "-png", str(pdf), str(output)], 8)
    text = run_local(["tesseract", str(output.with_suffix(".png")), "stdout", "-l", "spa", "--psm", "3"], 10)
    return normalized(text.decode("utf-8", errors="replace"))


def check_heading(text, case):
    cases = [re.sub(r"\s", "", entry) for entry in OFFICIAL_CASE.findall(text)]
    if ("COMISION PARA LA DEFENSA Y PROMOCION DE LA COMPETENCIA" not in text or not cases
            or set(cases) != {case}):
        raise SubmissionStatusError("The CDPC document heading did not identify the configured expediente.")


def acknowledged(ending):
    _, reasons, orders = ending.rpartition(" POR TANTO ")
    if not reasons:
        return False
    _, decision, first = (" " + orders).rpartition(" RESUELVE ")
    return bool(decision and ("RESUELVE " + first).startswith(ORDER + " ")
                and re.search(r"\bNOTIFIQUESE\b", first))


def check_original(document, case):
    if len(document) > PDF_LIMIT or not document.startswith(b"%PDF-"):
        raise SubmissionStatusError("Expected a bounded original CDPC PDF.")
    with TemporaryDirectory(prefix="govapi-cdpc-") as work:
        pdf = Path(work) / "decision.pdf"
        pdf.write_bytes(document)
        info = run_local(["pdfinfo", str(pdf)], 5)
        match = re.search(rb"^Pages:[ \t]+([0-9]{1,3})\s*$", info, re.M)
        if not match or not 2 <= int(match[1]) <= 60:
            raise SubmissionStatusError("The CDPC decision is outside the supported page range.")
        pages = int(match[1])
        check_heading(read_page(pdf, 1), case)
        ending = ""
        for page in range(pages, max(1, pages - 5), -1):
            ending = re.sub(r"[^A-Z0-9]+", " ", read_page(pdf, page)).strip() + " " + ending
            if acknowledged(" " + ending):
                return
        raise SubmissionStatusError("The operative section did not explicitly acknowledge the merger notification.")


class HondurasMerger:
    def __init__(self):
        self.verified = {}

    def status(self, reference):
        case, link = parse_reference(reference)
        check_index(download(INDEX, "application/json", 768 * 1024), case, link)
        document = download(urlsplit(link).path, "application/pdf", PDF_LIMIT)
        digest = hashlib.sha256(document).hexdigest()
        if self.verified.get(reference) != digest:
            try:
                check_original(document, case)
            except OSError:
                raise SubmissionStatusError("The CDPC original could not be read in local temporary storage.") from None
            self.verified[reference] = digest
        return {"state": HONDURAS_ACK, "source": SOURCE, "events": [], "document_digest": digest}
