"""Capture a public Bahrain tender opening through its normal browser entry point."""

import argparse
from hashlib import sha256
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import parse_qs, urlsplit

from adapters.bahrain_opening import BahrainOpening, LIMIT, outcome
from adapters.submission_status import SubmissionStatusError


HOST = "etendering.tenderboard.gov.bh"
LIST = f"https://{HOST}/Tenders/publicDash?viewFlag=InProcessTenders"
DETAIL = "/Tenders/tmsbidopen/TenderOpeningQCRStatusAction.action"


def public_report(response):
    url = urlsplit(response.url)
    query = parse_qs(url.query)
    return (response.request.is_navigation_request() and url.scheme == "https" and url.netloc == HOST
            and url.path == DETAIL and query.get("callAction") == ["showOpeningStatus_public"]
            and query.get("PublicUrl") == ["1"])


def capture(case):
    try:
        from playwright.sync_api import Error, sync_playwright
    except ImportError:
        raise SubmissionStatusError("Install playwright and its Chromium browser for capture.") from None
    try:
        with sync_playwright() as playwright:
            with playwright.chromium.launch() as browser:
                context = browser.new_context(accept_downloads=False)
                page = context.new_page()
                page.goto(LIST, wait_until="domcontentloaded", timeout=45000)
                table = page.locator("table#InProcessTenders")
                table.locator("tr.tblerow").first.wait_for(timeout=45000)
                # The browser renders the public list. Match its reference column exactly.
                ref = table.get_by_text(case["tender_reference"], exact=True)
                if ref.count() != 1 or ref.evaluate("cell => cell.tagName !== 'TD' || cell.cellIndex !== 1"):
                    raise SubmissionStatusError("The public list must contain one exact tender reference.")
                button = ref.locator("..").locator('a[onclick^="showOpeningStatus_Report("]')
                if button.count() != 1:
                    raise SubmissionStatusError("The Board has not published an opening report for the tender.")
                with context.expect_event("response", predicate=public_report, timeout=30000) as event:
                    button.click()
                response = event.value
                length = response.headers.get("content-length", "")
                if (response.status != 200 or not response.headers.get("content-type", "").lower().startswith("text/html")
                        or length.isdigit() and int(length) > LIMIT):
                    raise SubmissionStatusError("The Board did not return an opening report.")
                return response.body()
    except Error:
        raise SubmissionStatusError("Could not read the public opening report through its browser entry point.") from None


def atomic_write(path, data):
    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(data)
        name = Path(tmp.name)
    try:
        os.replace(name, path)
    finally:
        name.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description="Retain one exact public opening report outside Git.")
    parser.add_argument("slot", help="Local slot with an existing selector JSON file.")
    args = parser.parse_args()
    try:
        directory = os.environ.get("GOVAPI_BH_REPORTS_DIR")
        if not directory:
            raise ValueError("Set GOVAPI_BH_REPORTS_DIR.")
        reader = BahrainOpening(directory)
        case = reader.selection(args.slot)
        raw = capture(case)
        outcome(raw, case)
        digest = sha256(raw).hexdigest()
        atomic_write(reader.path(digest + ".html"), raw)
        atomic_write(reader.path(args.slot + ".sha256"), digest.encode("ascii"))
    except (SubmissionStatusError, OSError, ValueError) as error:
        parser.exit(1, str(error) + "\n")
    print("Captured the matched public tender opening report.")


if __name__ == "__main__":
    main()
