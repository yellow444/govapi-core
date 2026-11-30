"""Exercise the optional local file workflow against the real Core UI."""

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
EXAMPLES = ROOT / "docs/countries/ag"


@unittest.skipUnless(sync_playwright, "Playwright is optional for the browser check")
class AntiguaDegroupageTests(unittest.TestCase):
    def test_local_relationship_checks_and_country_switch(self):
        with ExitStack() as stack:
            playwright = stack.enter_context(sync_playwright())
            if not Path(playwright.chromium.executable_path).is_file():
                self.skipTest("Local Chromium installation required")
            browser = playwright.chromium.launch()
            stack.callback(browser.close)
            proc = subprocess.Popen([sys.executable, str(ROOT / "serve.py"), "--port", "0", "--all-plugins"],
                                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, cwd=ROOT)
            def stop():
                proc.terminate()
                proc.wait(timeout=10)
                proc.stdout.close()
            stack.callback(stop)
            url = re.search(rb"http://127\.0\.0\.1:\d+", proc.stdout.readline()).group().decode()
            page = browser.new_page()
            page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(url + "/") else route.abort())
            page.goto(url)
            page.locator('button[data-country="ag"]').click()
            report = page.locator("#ag-degroupage-result")
            manifest = (EXAMPLES / "EXAMPLE_MANIFEST.xml").read_bytes()
            houses = (EXAMPLES / "EXAMPLE_HOUSE_BILLS.xml").read_bytes()
            requests = []
            page.on("request", lambda request: requests.append(request.url))

            def fill(field, data):
                page.locator("#" + field).set_input_files({"name": "local.xml", "mimeType": "application/xml", "buffer": data})

            def check(source, house, expected):
                fill("ag-manifest-file", source)
                fill("ag-degroupage-file", house)
                page.locator("#ag-degroupage-form button").click()
                expect(report).to_contain_text(expected)
                self.assertNotIn("EXAMPLE-", report.inner_text())

            check(manifest, houses, "one master bill and 2 house bills")
            cases = [
                (manifest.replace(b"2099-06-01", b"2099-06-02"), houses, "must match"),
                (manifest.replace(b"DEMO", b"OTHER"), houses, "must match"),
                (manifest.replace(b"EXAMPLE-VOYAGE", b"OTHER"), houses, "must match"),
                (manifest.replace(b"EXAMPLE-MASTER", b"OTHER"), houses, "exactly one bill"),
                (manifest.replace(b"</Awmds>", b"<Bol_segment><Bol_id><Bol_reference>EXAMPLE-MASTER</Bol_reference></Bol_id></Bol_segment></Awmds>"), houses, "exactly one bill"),
                (manifest, houses.replace(b"EXAMPLE-HOUSE-B", b"EXAMPLE-HOUSE-A"), "repeated house"),
                (manifest, houses.replace(b">2</Line_number>", b">01</Line_number>"), "repeated house"),
                (manifest, houses.replace(b"<Master_bol_ref_number>EXAMPLE-MASTER", b"<Master_bol_ref_number>OTHER"), "different master"),
                (manifest, houses.replace(b"<Bol_nature>23", b"<Bol_nature>12"), "Bol_nature"),
                (manifest, houses.replace(b"2099-06-01", b"2099-02-29"), "calendar date"),
                (manifest, houses.replace(b"</Awbolds>", b"<Master_bol/></Awbolds>"), "one Master_bol"),
                (houses, manifest, "Expected Awmds"),
                (manifest, houses.replace(b"<Awbolds>", b"<!DOCTYPE Awbolds><Awbolds>"), "document type"),
                (manifest, b"x" * (1024 * 1024 + 1), "1 MiB"),
                (manifest, b"\xff", "UTF-8"),
            ]
            for source, house, expected in cases:
                with self.subTest(expected=expected):
                    check(source, house, expected)
            check(manifest, houses, "Local match")
            self.assertEqual(requests, [])
            page.locator('button[data-country="bz"]').click()
            expect(page.locator("#ag-degroupage-panel")).to_be_hidden()
            fill("bz-manifest-file", (ROOT / "docs/countries/bz/SYNTHETIC.xml").read_bytes())
            page.locator("#bz-manifest-form button").click()
            expect(page.locator("#bz-manifest-result")).to_contain_text("passed for 2 bills")
            page.locator('button[data-country="ag"]').click()
            expect(report).to_have_text("")
            self.assertEqual(page.locator("#ag-manifest-file").input_value(), "")
            self.assertEqual(page.locator("#ag-degroupage-file").input_value(), "")
