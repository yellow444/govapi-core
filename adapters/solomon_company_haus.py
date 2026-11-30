"""Read one company row in a digest-pinned, operator-saved Company Haus result."""

from hashlib import sha256
from pathlib import Path
import re
from urllib.parse import urlsplit

from adapters.pacific_company_register import LOOKUP_FAILED, matching_status, select_company
from adapters.submission_status import SubmissionStatusError


GUIDE = "https://www.solomonbusinessregistry.gov.sb/companies/how-to-search-companies/"
MAX_BYTES = 2 * 1024 * 1024


def selector(reference):
    identity, separator, digest = reference.rpartition("|")
    if not separator or not re.fullmatch(r"[a-f0-9]{64}", digest):
        raise ValueError("Choose the digest of the saved Company Haus result.")
    select_company("sb", identity)
    return identity, digest


def read_result(raw, identity):
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        raise SubmissionStatusError("Install beautifulsoup4 in Core to read the saved Company Haus result.") from None
    doc = BeautifulSoup(raw, "html.parser")
    forms = doc.select("form#viewInstanceForm")
    if (not doc.title or doc.title.get_text(strip=True) != "Entity Search" or len(forms) != 1
            or not doc.select(f'a[href="{GUIDE}"]')
            or urlsplit(forms[0].get("action", "")).path != "/sb-master/viewInstance/update.html"):
        raise SubmissionStatusError(LOOKUP_FAILED)
    form = forms[0]
    count = form.select(".appPagerBanner")
    if len(count) != 1 or not (total := re.fullmatch(r"(\d+) Results?", count[0].get_text(strip=True), re.I)):
        raise SubmissionStatusError(LOOKUP_FAILED)
    rows = []
    for row in form.select(".registerItemSearch-results-page-line"):
        def text(selector):
            cells = row.select(selector)
            return cells[0].get_text(" ", strip=True) if len(cells) == 1 else ""

        rows.append({"title": text("a.appItemSearchResult"), "company": text("abbr.appBadgeCompanies") == "COM",
                     "status": text(".Status .appMinimalValue"), "date": text(".RegistrationDate .appMinimalValue")})
    return matching_status("sb", identity, rows, int(total[1]))


class SolomonCompanyRegister:
    def __init__(self, directory):
        self.directory = Path(directory).resolve()
        if self.directory.is_relative_to(Path(__file__).resolve().parents[1]) or not self.directory.is_dir():
            raise ValueError("Set GOVAPI_SB_COMPANY_DIR to a private directory outside the checkout.")

    def binding(self, reference):
        identity, _ = selector(reference)
        return sha256(f"sb|{identity}".encode()).hexdigest()

    def status(self, reference):
        identity, digest = selector(reference)
        path = (self.directory / f"{digest}.html").resolve()
        if path.parent != self.directory or not path.is_file():
            raise SubmissionStatusError("The selected original Company Haus search is unavailable.")
        try:
            with path.open("rb") as stream:
                raw = stream.read(MAX_BYTES + 1)
        except OSError:
            raise SubmissionStatusError("The selected original Company Haus search is unavailable.") from None
        if len(raw) > MAX_BYTES or sha256(raw).hexdigest() != digest:
            raise SubmissionStatusError("The saved Company Haus result does not match its configured digest.")
        return read_result(raw, identity)
