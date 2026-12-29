"""Exercise the Singapore GeBIZ result rendering without provider traffic."""

from contextlib import ExitStack
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import urlsplit, parse_qs

try:
    from playwright.sync_api import expect, sync_playwright
except ImportError:
    sync_playwright = None


ROOT = Path(__file__).resolve().parents[1]
TENDER = "ACR000ETT21000001"


@unittest.skipUnless(sync_playwright, "Playwright is optional for the browser check")
class SingaporeGebizBrowserTests(unittest.TestCase):
    def test_public_result_attribution_and_dynamic_text_are_safe(self):
        with ExitStack() as stack, tempfile.TemporaryDirectory() as temp:
            config = Path(temp) / "status.json"
            config.write_text(json.dumps({"sg": {"my-tender": TENDER}}), encoding="utf-8")
            playwright = stack.enter_context(sync_playwright())
            if not Path(playwright.chromium.executable_path).is_file():
                self.skipTest("Local Chromium installation required")
            browser = playwright.chromium.launch()
            stack.callback(browser.close)
            proc = subprocess.Popen(
                [sys.executable, str(ROOT / "serve.py"), "--plugin", str(ROOT / "plugins/sg.json"),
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
                self.assertEqual(query, {"country": ["sg"], "reference": ["my-tender"]})
                route.fulfill(status=200, json={
                    "kind": "GeBIZ published tender result",
                    "state": "Awarded by Items",
                    "events": [],
                    "tender_no": TENDER,
                    "record_count": 1,
                    "results": [{
                        "agency": "<img src=x onerror=alert(1)>",
                        "award_date": "2025-01-02",
                        "awarded_amt": "562500",
                        "currency": "SGD",
                        "tender_detail_status": "Awarded by Items",
                        "supplier_name": "Example supplier",
                        "tender_description": "<b>Example tender</b>",
                    }],
                    "source": "Synthetic source",
                    "source_url": "javascript:alert(1)",
                    "licence_url": "javascript:alert(1)",
                    "dataset_updated_at": "2026-04-26T00:00:00Z",
                    "dataset_freshness": "Dataset last updated 2026-04-26T00:00:00Z",
                    "read_at": "2026-12-01T10:00:00+00:00",
                    "attribution": "Attribution accessed 2026-12-01.",
                })

            page.route("**/*", loopback_only)
            page.route("**/api/provider-status?*reference=my-tender", provide_synthetic_result)
            page.goto(base_url)
            page.locator('#countries [data-country="sg"]').click()
            reference = page.locator("#provider-reference")
            expect(reference).to_be_enabled()
            expect(reference).to_contain_text("my-tender")
            page.locator("#provider-check").click()

            result = page.locator("#provider-result")
            expect(result).to_contain_text("Awarded by Items")
            expect(result).to_contain_text("Dataset read 2026-12-01T10:00:00+00:00")
            expect(result).to_contain_text("Dataset last updated 2026-04-26T00:00:00Z")
            events = page.locator("#provider-events")
            expect(events).to_contain_text("<img src=x onerror=alert(1)>")
            expect(events).to_contain_text("Award date 2025-01-02")
            expect(events).to_contain_text("Award amount 562500 SGD")
            expect(events).to_contain_text("Example supplier")
            expect(events).to_contain_text("<b>Example tender</b>")
            self.assertEqual(events.locator("img").count(), 0)
            self.assertEqual(events.locator("a").count(), 2)
            self.assertEqual(events.locator("a").nth(0).get_attribute("href"),
                             "https://data.gov.sg/datasets/d_acde1106003906a75c3fa052592f2fcb/view")
            self.assertEqual(events.locator("a").nth(1).get_attribute("href"),
                             "https://developers.data.gov.sg/open-data-licence")
            self.assertTrue(requests)
            self.assertTrue(all(url.startswith(base_url + "/") for url in requests), requests)


if __name__ == "__main__":
    unittest.main()
