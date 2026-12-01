"""Exercise the PRH company-status UI using a local synthetic response only."""

from contextlib import ExitStack
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import parse_qs, urlsplit

try:
    from playwright.sync_api import expect, sync_playwright
except ImportError:
    sync_playwright = None


ROOT = Path(__file__).resolve().parents[1]
BUSINESS_ID = "1234567-1"  # PRH's documented structural example; synthetic fixture only.


@unittest.skipUnless(sync_playwright, "Playwright is optional for the browser check")
class PrhCompanyStatusBrowserTests(unittest.TestCase):
    def test_public_status_projection_attribution_and_dynamic_text_are_safe(self):
        with ExitStack() as stack, tempfile.TemporaryDirectory() as temp:
            config = Path(temp) / "status.json"
            config.write_text(json.dumps({"fi": {"company": "prh:" + BUSINESS_ID}}), encoding="utf-8")
            playwright = stack.enter_context(sync_playwright())
            if not Path(playwright.chromium.executable_path).is_file():
                self.skipTest("Local Chromium installation required")
            browser = playwright.chromium.launch()
            stack.callback(browser.close)
            proc = subprocess.Popen(
                [sys.executable, str(ROOT / "serve.py"), "--plugin", str(ROOT / "plugins/fi.json"),
                 "--status-config", str(config), "--port", "0"],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, cwd=ROOT,
            )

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

            def loopback_only(route):
                url = route.request.url
                requests.append(url)
                if url.startswith(base_url + "/"):
                    route.continue_()
                else:
                    route.abort()

            def provide_synthetic_result(route):
                query = parse_qs(urlsplit(route.request.url).query)
                self.assertEqual(query, {"country": ["fi"], "reference": ["company"]})
                route.fulfill(status=200, json={
                    "kind": "PRH Finnish Trade Register company status",
                    "state": "Company record matched; source status codes follow",
                    "events": [],
                    "trade_register_status_code": "1_1",
                    "business_id_status_code": "1",
                    "company_situations": [{
                        "code": "SANE", "registered_on": "2025-03-04", "ended_on": None,
                    }],
                    "registration_date": "2020-05-06",
                    "end_date": None,
                    "record_last_modified": "2026-11-30T09:08:07",
                    "read_at": "2026-12-01T12:00:00Z",
                    "source": "PRH Finnish Business Information System open data",
                    "source_url": "https://avoindata.prh.fi/en",
                    "licence_url": "https://creativecommons.org/licenses/by/4.0/",
                    "attribution": "Source: PRH open data; CC BY 4.0.",
                    "company_name": "SECRET company name",
                    "address": "SECRET address",
                })

            page.route("**/*", loopback_only)
            page.route("**/api/provider-status?*reference=company", provide_synthetic_result)
            page.goto(base_url)
            page.locator('#countries [data-country="fi"]').click()
            reference = page.locator("#provider-reference")
            expect(reference).to_be_enabled()
            expect(reference).to_contain_text("company")
            page.locator("#provider-check").click()

            result = page.locator("#provider-result")
            expect(result).to_contain_text("Trade Register status code 1_1")
            expect(result).to_contain_text("Business ID status code 1")
            expect(result).to_contain_text("Source record last modified 2026-11-30T09:08:07 (timezone not specified)")
            expect(result).to_contain_text("Core read at 2026-12-01T12:00:00Z")
            events = page.locator("#provider-events")
            expect(events).to_contain_text("Company situation code SANE")
            expect(events).to_contain_text("Registered 2025-03-04")
            expect(events).not_to_contain_text("SECRET company name")
            expect(events).not_to_contain_text("SECRET address")
            self.assertEqual(events.locator("img").count(), 0)
            self.assertEqual(events.locator("a").count(), 2)
            self.assertEqual(events.locator("a").nth(0).get_attribute("href"), "https://avoindata.prh.fi/en")
            self.assertEqual(events.locator("a").nth(1).get_attribute("href"),
                             "https://creativecommons.org/licenses/by/4.0/")
            self.assertTrue(requests)
            self.assertTrue(all(url.startswith(base_url + "/") for url in requests), requests)


if __name__ == "__main__":
    unittest.main()
