"""Exercise the FDA decision UI using a local synthetic response only."""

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
K_NUMBER = "K123456"  # Format-only synthetic test fixture.


@unittest.skipUnless(sync_playwright, "Playwright is optional for the browser check")
class Fda510kBrowserTests(unittest.TestCase):
    def test_decision_dates_attribution_and_dynamic_text_are_safe(self):
        with ExitStack() as stack, tempfile.TemporaryDirectory() as temp:
            config = Path(temp) / "status.json"
            config.write_text(json.dumps({"us": {"my-device": "fda510k:" + K_NUMBER}}), encoding="utf-8")
            playwright = stack.enter_context(sync_playwright())
            if not Path(playwright.chromium.executable_path).is_file():
                self.skipTest("Local Chromium installation required")
            browser = playwright.chromium.launch()
            stack.callback(browser.close)
            proc = subprocess.Popen(
                [sys.executable, str(ROOT / "serve.py"), "--plugin", str(ROOT / "plugins/us.json"),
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

            def provide_status(route):
                query = parse_qs(urlsplit(route.request.url).query)
                self.assertEqual(query, {"country": ["us"], "reference": ["my-device"]})
                route.fulfill(status=200, json={
                    "kind": "FDA 510(k) published decision",
                    "state": "SESE · Substantially Equivalent",
                    "decision_code": "SESE",
                    "decision_date": "2026-01-02",
                    "date_received": "2025-12-03",
                    "dataset_updated_at": "2026-01-03",
                    "dataset_freshness": "FDA dataset updated 2026-01-03",
                    "read_at": "2026-01-04T12:00:00Z",
                    "source_url": "https://www.fda.gov/medical-devices/510k-clearances/search-releasable-510k-database",
                    "api_url": "https://open.fda.gov/apis/device/510k/",
                    "licence_url": "https://open.fda.gov/terms/",
                    "attribution": "Synthetic source attribution with no record identifier.",
                    "applicant": "SECRET applicant",
                    "device_name": "SECRET device",
                    "k_number": K_NUMBER,
                })

            page.route("**/*", loopback_only)
            page.route("**/api/provider-status?*reference=my-device", provide_status)
            page.goto(base_url)
            page.locator('#countries [data-country="us"]').click()
            reference = page.locator("#provider-reference")
            expect(reference).to_be_enabled()
            expect(reference).to_contain_text("my-device")
            page.locator("#provider-check").click()

            result = page.locator("#provider-result")
            expect(result).to_contain_text("SESE · Substantially Equivalent")
            expect(result).to_contain_text("Decision date 2026-01-02")
            expect(result).to_contain_text("FDA received date 2025-12-03")
            expect(result).to_contain_text("FDA dataset updated 2026-01-03")
            expect(result).to_contain_text("Core read at 2026-01-04T12:00:00Z")
            events = page.locator("#provider-events")
            expect(events).to_contain_text("Synthetic source attribution")
            expect(events).not_to_contain_text("SECRET applicant")
            expect(events).not_to_contain_text("SECRET device")
            expect(events).not_to_contain_text(K_NUMBER)
            self.assertEqual(events.locator("a").count(), 3)
            self.assertEqual(events.locator("a").nth(0).get_attribute("href"),
                             "https://www.fda.gov/medical-devices/510k-clearances/search-releasable-510k-database")
            self.assertEqual(events.locator("a").nth(1).get_attribute("href"), "https://open.fda.gov/apis/device/510k/")
            self.assertEqual(events.locator("a").nth(2).get_attribute("href"), "https://open.fda.gov/terms/")
            self.assertTrue(requests)
            self.assertTrue(all(url.startswith(base_url + "/") for url in requests), requests)


if __name__ == "__main__":
    unittest.main()
