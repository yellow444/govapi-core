"""Read one public company through the registry's normal anonymous search form."""

from datetime import datetime
from hashlib import sha256
import re
from urllib.parse import urlsplit

from adapters.submission_status import SubmissionStatusError
from public_case_watch import COMPANY_REGISTERS, COMPANY_STATES


PNG_SEARCH = "https://www.ipa.gov.pg/Corp/Search.aspx"
LOOKUP_FAILED = "The registry did not return one matching company with a recognized registration status."


def select_company(country, reference):
    number, separator, name = reference.partition("|")
    pattern = r"1-[0-9]{1,10}" if country == "pg" else r"[0-9]{8}"
    if (not separator or not re.fullmatch(pattern, number) or not 1 <= len(name) <= 240
            or name != " ".join(name.split()) or not name.isprintable() or "|" in name):
        raise ValueError("Choose a company registration number and the exact legal name as displayed.")
    return number, name


def matching_status(country, reference, rows, total):
    number, name = select_company(country, reference)
    if total != len(rows) or len(rows) > 10:
        raise SubmissionStatusError(LOOKUP_FAILED)
    suffix = f" {number}" if country == "pg" else f" ({number})"
    matches = [row for row in rows if row.get("company") is True and (row.get("title") or "").endswith(suffix)]
    if (len(matches) != 1 or matches[0]["title"] != name + suffix
            or matches[0].get("status") not in COMPANY_STATES[country]):
        raise SubmissionStatusError(LOOKUP_FAILED)
    row = matches[0]
    try:
        registered = datetime.strptime(row.get("date"), "%d/%m/%Y" if country == "pg" else "%d-%b-%Y").date()
    except (ValueError, TypeError):
        raise SubmissionStatusError(LOOKUP_FAILED) from None
    return {"state": row["status"], "registration_date": registered.isoformat(),
            "source": COMPANY_REGISTERS[country][0], "events": []}


def png_search(page, number):
    page.goto(PNG_SEARCH, wait_until="commit")
    search = page.get_by_placeholder("Search", exact=True)
    search.wait_for()
    if urlsplit(page.url).netloc != "www.ipa.gov.pg" or urlsplit(page.url).scheme != "https":
        raise SubmissionStatusError(LOOKUP_FAILED)
    search.fill(number)
    with page.expect_response(lambda r: urlsplit(r.url).path == "/Api/Corp/SearchCorp"):
        page.locator('[id="ToolbarButton.00"]').click()
    rows = page.locator(".vue-search-results .row:visible")
    rows.first.wait_for()
    values = rows.evaluate_all("""rows => rows.map(row => {
        const field = key => row.querySelector('[data-vuelocalresourcekey="EntitySearch.' + key + '"]')
            ?.closest('strong')?.nextElementSibling?.textContent.trim();
        return {title: row.querySelector('a')?.textContent.trim(), company: field('EntityType') === 'Companies',
                date: field('RegistrationDate'), status: field('EntityStatus')};
    })""")
    count = page.locator(".VuePagination__count").first.text_content().strip()
    found = re.fullmatch(r"Showing 1 to [0-9]+ of ([0-9]+) records?", count)
    # IPA displays "One record" for an exact result.
    total = int(found[1]) if found else 1 if count in ("One record", "1 record") else 0
    return values, total


class PacificCompanyRegister:
    def __init__(self, country):
        self.country = country

    def binding(self, reference):
        select_company(self.country, reference)
        return sha256(f"{self.country}|{reference}".encode()).hexdigest()

    def status(self, reference):
        number, _ = select_company(self.country, reference)
        try:
            from playwright.sync_api import Error, sync_playwright
        except ImportError:
            raise SubmissionStatusError("Install Playwright and Chromium in the Core environment for the public register.") from None
        try:
            with sync_playwright() as runner:
                browser = runner.chromium.launch()
                try:
                    page = browser.new_page(locale="en-US")
                    page.set_default_timeout(45000)
                    rows, total = png_search(page, number)
                finally:
                    browser.close()
        except Error:
            raise SubmissionStatusError("The public registry form is unavailable. Check Chromium and the official search page.") from None
        return matching_status(self.country, reference, rows, total)
