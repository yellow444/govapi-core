"""Exercise typed operation evidence in the local, read-only service directory UI."""

from contextlib import ExitStack
from pathlib import Path
import re
import subprocess
import sys
import unittest

try:
    from playwright.sync_api import expect, sync_playwright
except ImportError:
    sync_playwright = None


ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(sync_playwright, "Playwright is optional for the browser check")
class ServiceDirectoryEvidenceBrowserTests(unittest.TestCase):
    def test_typed_labels_unknown_states_and_unmapped_service(self):
        with ExitStack() as stack:
            playwright = stack.enter_context(sync_playwright())
            if not Path(playwright.chromium.executable_path).is_file():
                self.skipTest("Local Chromium installation required")
            browser = playwright.chromium.launch()
            stack.callback(browser.close)
            proc = subprocess.Popen([sys.executable, str(ROOT / "serve.py"), "--port", "0"],
                                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, cwd=ROOT)

            def stop():
                proc.terminate()
                proc.wait(timeout=10)
                proc.stdout.close()

            stack.callback(stop)
            line = proc.stdout.readline()
            match = re.search(rb"http://127\.0\.0\.1:\d+", line)
            self.assertIsNotNone(match, line.decode(errors="replace"))
            base_url = match.group().decode()
            page = browser.new_page()
            requests = []

            def allow_loopback_only(route):
                url = route.request.url
                requests.append(url)
                if url.startswith(base_url + "/"):
                    route.continue_()
                else:
                    route.abort()

            def bind_togo_notice_step(route):
                response = route.fetch()
                payload = response.json()
                service = next(item for item in payload["services"]
                               if item["name"] == "SNCJ individual criminal-record extract (B3 or CJE)")
                service["deferred_check"]["operations"] = ["addressed_notice"]
                route.fulfill(response=response, json=payload)

            page.route("**/*", allow_loopback_only)
            page.route("**/api/service-directory/TGO", bind_togo_notice_step)
            page.goto(base_url)
            page.locator("#service-directory summary").click()
            select = page.locator("#directory-country")
            expect(select).to_be_enabled()
            cards = page.locator("#directory-services")

            select.select_option("DEU")
            expect(cards).to_contain_text("FIT-Connect")
            evidence = cards.locator("details").filter(has_text="Typed operation evidence")
            expect(evidence).to_have_count(1)
            evidence.locator("summary").click()
            expect(evidence).to_contain_text("Provider TEST")
            expect(evidence).to_contain_text("Unknown (no typed record)")
            expect(cards).to_contain_text("Deferred operator check")

            select.select_option("DNK")
            expect(cards).to_contain_text("Folketinget resolution proposals")
            evidence = cards.locator("details").filter(has_text="Typed operation evidence")
            expect(evidence).to_have_count(1)
            evidence.locator("summary").click()
            expect(evidence).to_contain_text("Official public read")
            expect(evidence).to_contain_text("Unknown (no typed record)")

            select.select_option("MWI")
            expect(cards).to_contain_text("MRA EIS electronic invoices")
            evidence = cards.locator("details").filter(has_text="Typed operation evidence")
            expect(evidence).to_have_count(1)
            evidence.locator("summary").click()
            expect(evidence).to_contain_text("Source only")
            expect(evidence).to_contain_text("Local fixture")
            self.assertNotIn("Provider TEST", evidence.inner_text())

            page.set_viewport_size({"width": 390, "height": 844})
            self.assertTrue(cards.evaluate("element => element.scrollWidth <= element.clientWidth"))

            select.select_option("TGO")
            expect(cards).to_contain_text("SNCJ individual criminal-record extract (B3 or CJE)")
            togo_service = cards.locator("section").filter(
                has=page.get_by_role("heading", name="SNCJ individual criminal-record extract (B3 or CJE)"))
            evidence = togo_service.locator("details").filter(has_text="Typed operation evidence")
            evidence.locator("summary").click()
            notice = evidence.locator("dl").locator("dd").nth(3)
            expect(notice).to_contain_text("Operator next step:")
            expect(notice).to_contain_text("Match a correction or ready notice to delivery")
            tracker_source = evidence.get_by_role("link", name="Tracker and migration")
            expect(tracker_source).to_have_attribute(
                "href", "https://service-public.gouv.tg/no-account/user/service/66ad0d1a77147a240f6d7547/request/search")
            expect(togo_service).not_to_contain_text("Deferred operator check")
            self.assertTrue(cards.evaluate("element => element.scrollWidth <= element.clientWidth"))

            select.select_option("NIC")
            expect(cards).to_contain_text("VUCEN Export System · CNRCST regulated-product permit linked to an export case")
            nicaragua_service = cards.locator("section").filter(
                has=page.get_by_role("heading", name="VUCEN Export System · CNRCST regulated-product permit linked to an export case"))
            nicaragua_evidence = nicaragua_service.locator("details").filter(has_text="Typed operation evidence")
            nicaragua_evidence.locator("summary").click()
            nicaragua_notice = nicaragua_evidence.locator("dl").locator("dd").nth(3)
            expect(nicaragua_notice).to_contain_text("Source only")
            expect(nicaragua_notice).to_contain_text("Operator next step:")
            expect(nicaragua_notice).to_contain_text("registered mailbox and Avisos history for the approval notice")
            expect(nicaragua_service).not_to_contain_text("Deferred operator check")
            self.assertTrue(cards.evaluate("element => element.scrollWidth <= element.clientWidth"))

            select.select_option("NGA")
            expect(cards).to_contain_text("Typed operation evidence is unclassified; no explicit service mapping is recorded.")
            self.assertEqual(cards.get_by_text("Unknown (no typed record)").count(), 0)
            self.assertTrue(requests)
            self.assertTrue(all(url.startswith(base_url + "/") for url in requests), requests)


if __name__ == "__main__":
    unittest.main()
