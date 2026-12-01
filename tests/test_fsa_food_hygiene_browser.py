"""Exercise the FSA rating projection in a loopback browser with synthetic data."""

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


@unittest.skipUnless(sync_playwright, "Playwright is optional for the browser check")
class FsaFoodHygieneBrowserTests(unittest.TestCase):
    def test_public_rating_and_attribution_are_rendered_without_raw_record_fields(self):
        with ExitStack() as stack, tempfile.TemporaryDirectory() as temp:
            config = Path(temp) / "status.json"
            config.write_text(json.dumps({"gb": {"public-rating": "fhrs:987654321"}}), encoding="utf-8")
            playwright = stack.enter_context(sync_playwright())
            if not Path(playwright.chromium.executable_path).is_file():
                self.skipTest("Local Chromium installation required")
            browser = playwright.chromium.launch()
            stack.callback(browser.close)
            proc = subprocess.Popen(
                [sys.executable, str(ROOT / "serve.py"), "--plugin", str(ROOT / "plugins/gb.json"),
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
                self.assertEqual(query, {"country": ["gb"], "reference": ["public-rating"]})
                route.fulfill(status=200, json={
                    "kind": "FSA public food hygiene rating",
                    "state": "FSA rating record matched",
                    "events": [],
                    "scheme": "FHIS",
                    "rating_value": "Pass and Eat Safe",
                    "rating_date": "2026-11-20",
                    "new_rating_pending": True,
                    "read_at": "2026-12-02T12:00:00Z",
                    "source": "Food Standards Agency food hygiene ratings",
                    "source_url": "https://ratings.food.gov.uk/open-data",
                    "licence_url": "https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/",
                    "attribution": "Contains public FSA rating data under OGL v3.",
                    "BusinessName": "SECRET business name",
                    "address": "SECRET address",
                })

            page.route("**/*", loopback_only)
            page.route("**/api/provider-status?*reference=public-rating", provide_synthetic_result)
            page.goto(base_url)
            page.locator('#countries [data-country="gb"]').click()
            reference = page.locator("#provider-reference")
            expect(reference).to_be_enabled()
            expect(reference).to_contain_text("public-rating")
            page.locator("#provider-check").click()

            result = page.locator("#provider-result")
            expect(result).to_contain_text("FHIS · Pass and Eat Safe")
            expect(result).to_contain_text("FSA rating date 2026-11-20")
            expect(result).to_contain_text("Core read 2026-12-02T12:00:00Z")
            events = page.locator("#provider-events")
            expect(events).to_contain_text("pending publication")
            expect(events).to_contain_text("Contains public FSA rating data")
            expect(events).not_to_contain_text("SECRET business name")
            expect(events).not_to_contain_text("SECRET address")
            self.assertEqual(events.locator("a").count(), 2)
            self.assertEqual(events.locator("a").nth(0).get_attribute("href"), "https://ratings.food.gov.uk/open-data")
            self.assertEqual(events.locator("a").nth(1).get_attribute("href"),
                             "https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/")
            self.assertTrue(requests)
            self.assertTrue(all(url.startswith(base_url + "/") for url in requests), requests)


if __name__ == "__main__":
    unittest.main()
