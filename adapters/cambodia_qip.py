"""Read a CDC investment certificate and the national verifier result saved by its holder."""
from email import policy
from email.parser import BytesParser
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
from urllib.parse import urlsplit

from adapters.submission_status import SubmissionStatusError
from public_case_watch import KH_ISSUED, KH_SAMPLE, KH_SOURCE, KH_URL


LIMIT = 16 * 1024 * 1024
KHMER_VALID = "ឯកសារមានសុពលភាព"
KHMER_ISSUER = "ក្រុមប្រឹក្សាអភិវឌ្ឍន៍កម្ពុជា"
FRAME_TITLE = "Decentralised Rendered Certificate"
ERROR = "The original CDC certificate and the saved Verify.gov.kh result did not match."


def selector(reference):
    match = re.fullmatch(r"(sample|issued)\|([a-f0-9]{64})\|([1-9][0-9]{0,2})\|([a-f0-9]{64})", reference)
    if not match:
        raise ValueError("Select sample or issued, the original PDF digest, page number and saved MHTML digest.")
    return match.groups()


def binding(reference):
    selector(reference)
    return sha256(("kh|" + reference).encode()).hexdigest()


def read_certificate(data, page_number):
    try:
        from pypdf import PdfReader
        from pypdf.errors import PyPdfError
    except ImportError:
        raise SubmissionStatusError("Install pypdf in the Core environment to read the CDC certificate.") from None
    try:
        pdf = PdfReader(BytesIO(data), strict=True)
        if pdf.is_encrypted or not 1 <= page_number <= len(pdf.pages) <= 999:
            raise ValueError
        page = pdf.pages[page_number - 1]
        text = page.extract_text(extraction_mode="layout")
        if not text or len(text) > 180000:
            raise ValueError
        lines = [" ".join(line.split()) for line in text.splitlines()]
        for heading in ("Investment Registration Certificate of Qualified Investment Project",
                        "Council for the Development of Cambodia"):
            if not any(heading in line for line in lines):
                raise ValueError
        fields = {}
        for key in ("Name of the Company", "Registration Number"):
            rows = [line for line in lines if line.startswith("- " + key)]
            if len(rows) != 1:
                raise ValueError
            value = rows[0][len(key) + 2:].lstrip(" ÷:").strip()
            if not value or len(value) > 250 or not value.isprintable():
                raise ValueError
            fields[key] = value
        origins = set()
        for annotation in page.get("/Annots", []):
            action = annotation.get_object().get("/A")
            if action and action.get_object().get("/S") == "/URI":
                uri = str(action.get_object().get("/URI", ""))
                if re.fullmatch(r"https://verify\.gov\.kh/verify/[A-Za-z0-9]{32}\?key=[A-Za-z0-9]{64}", uri):
                    origins.add(uri)
        if len(origins) != 1:
            raise ValueError
        return origins.pop(), fields["Name of the Company"], fields["Registration Number"]
    except (ValueError, KeyError, TypeError, IndexError, AttributeError, OSError, PyPdfError, RecursionError, NotImplementedError):
        raise SubmissionStatusError(ERROR) from None


def document_state(mode):
    return KH_SAMPLE if mode == "sample" else KH_ISSUED


def capture_pages(data, origin):
    from bs4 import BeautifulSoup

    mail = BytesParser(policy=policy.default).parsebytes(data)
    if mail.get_content_type() != "multipart/related" or mail.get_all("Snapshot-Content-Location") != [origin]:
        raise ValueError
    parts = [part for part in mail.iter_parts() if part.get_content_type() == "text/html"]
    main, = [part for part in parts if part.get_all("Content-Location") == [origin]]

    def parse(part):
        body = part.get_payload(decode=True)
        if not body or len(body) > 1024 * 1024:
            raise ValueError
        return BeautifulSoup(body.decode("utf-8-sig"), "html.parser")

    page = parse(main)
    frame, = page.find_all("iframe", title=FRAME_TITLE)
    src = frame.get("src", "")
    if not re.fullmatch(r"cid:[^<>\s]+", src):
        raise ValueError
    renderer, = [part for part in parts if part.get_all("Content-ID") == ["<" + src[4:] + ">"]]
    location, = renderer.get_all("Content-Location", [])
    url = urlsplit(location)
    if url.scheme != "https" or url.netloc != "renderer.verify.gov.kh":
        raise ValueError
    return page, parse(renderer)


def rendered_fields(renderer):
    labels = {"Certificate", "Company", "Reg Number"}
    candidates = []
    for table in renderer.find_all("table"):
        fields = {}
        for row in table.find_all("tr"):
            if row.find_parent("table") is not table:
                continue
            cells = row.find_all(["th", "td"], recursive=False)
            if [cell.name for cell in cells] != ["th", "td"]:
                continue
            heading = cells[0].get_text(" ", strip=True)
            label = next((name for name in labels if heading == name or heading.endswith(" " + name)), None)
            if label:
                if label in fields:
                    raise ValueError
                english, = [s for s in cells[1].stripped_strings if not re.search(r"[\u1780-\u17ff]", s)]
                fields[label] = " ".join(english.split())
        if fields.keys() == labels:
            candidates.append(fields)
    result, = candidates
    return result


def verify_capture(data, mode, origin, company, registration):
    try:
        page, renderer = capture_pages(data, origin)
        heading, = page.find_all("h2")
        issuer_label, = [p for p in page.find_all("p") if p.get_text(strip=True) == "ចេញដោយ"]
        issuer = issuer_label.find_next_sibling()
        if (heading.get_text(strip=True) != KHMER_VALID or issuer is None or issuer.name != "p"
                or issuer.get_text(strip=True) != KHMER_ISSUER):
            raise ValueError
        fields = rendered_fields(renderer)
        if mode == "sample":
            # The issuer's PDF and its renderer typeset the dotted blanks differently.
            if (fields["Certificate"] != "Qualified Investment Project (sample)"
                    or not all(re.fullmatch(r"\.{3,} \(CAMBODIA\) CO\., LTD\.", s)
                               for s in (company, fields["Company"]))
                    or not all(re.fullmatch(r"CDC-12\.{3,}(?:-\.{3,})?", s)
                               for s in (registration, fields["Reg Number"]))):
                raise ValueError
        elif (mode != "issued" or fields["Certificate"] != "Qualified Investment Project"
              or "..." in company or "..." in registration
              or fields["Company"] != company or fields["Reg Number"] != registration):
            raise ValueError
    except ImportError:
        raise SubmissionStatusError("Install beautifulsoup4 in the Core environment to read the saved verifier page.") from None
    except (ValueError, KeyError, TypeError, IndexError, AttributeError, RecursionError):
        raise SubmissionStatusError(ERROR) from None


class CdcVerification:
    def __init__(self, directory):
        self.directory = Path(directory).expanduser().resolve() if directory else None
        if self.directory is None or not self.directory.is_dir() or self.directory.is_relative_to(Path(__file__).resolve().parents[1]):
            raise ValueError("Set GOVAPI_KH_EVIDENCE_DIR to a private directory outside Core.")

    def pinned_file(self, digest, suffix):
        path = (self.directory / (digest + suffix)).resolve()
        try:
            if path.parent != self.directory or not path.is_file() or path.stat().st_size > LIMIT:
                raise ValueError
            with path.open("rb") as stream:
                data = stream.read(LIMIT + 1)
            if len(data) > LIMIT or sha256(data).hexdigest() != digest:
                raise ValueError
            return data
        except (ValueError, OSError):
            raise SubmissionStatusError("The selected CDC evidence file is missing or differs from its pinned digest.") from None

    def status(self, reference):
        mode, pdf_digest, page, mhtml_digest = selector(reference)
        origin, company, registration = read_certificate(self.pinned_file(pdf_digest, ".pdf"), int(page))
        verify_capture(self.pinned_file(mhtml_digest, ".mhtml"), mode, origin, company, registration)
        return {"source": KH_SOURCE, "source_url": KH_URL, "state": document_state(mode),
                "retrieval": "operator-saved", "events": []}
