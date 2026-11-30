from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
from importlib.util import find_spec
import json
import unittest

from adapters.pacific_company_register import PacificCompanyRegister, matching_status, select_company
from adapters.solomon_company_haus import GUIDE, SolomonCompanyRegister
from adapters.submission_status import SubmissionStatusError
from serve import BellExport


class PacificCompanyTests(unittest.TestCase):
    def test_company_identity_complete_page_and_public_date(self):
        name = "EXAMPLE COMPANY LIMITED"
        for country, number, title, date in (("pg", "1-0", name + " 1-0", "07/02/2099"),
                                              ("sb", "00000000", name + " (00000000)", "07-Feb-2099")):
            reference = number + "|" + name
            row = {"company": True, "title": title, "status": "Removed", "date": date}
            with self.subTest(country=country):
                result = matching_status(country, reference, [row], 1)
                self.assertEqual((result["state"], result["registration_date"]), ("Removed", "2099-02-07"))
                self.assertNotIn(name, str(result))
                for rows, total in (([row], 2), ([row, row], 2), ([{**row, "date": "?"}], 1),
                                    ([{**row, "title": title.lower()}], 1), ([{**row, "company": False}], 1),
                                    ([{**row, "status": "made up"}], 1), ([row, {**row, "title": "B" + title}], 2)):
                    with self.assertRaises(SubmissionStatusError):
                        matching_status(country, reference, rows, total)
                for bad in (number, reference + "|other", "X|" + name, number + "|", number + "|A\nB"):
                    with self.assertRaises(ValueError):
                        select_company(country, bad)

    def test_archive_binding_observations_and_source(self):
        for country, number in (("pg", "1-0"), ("sb", "00000000")):
            with self.subTest(country=country), TemporaryDirectory() as directory:
                alias = "my-company"
                ref = number + "|EXAMPLE COMPANY LIMITED"
                if country == "sb":
                    reader = SolomonCompanyRegister(directory)
                    ref += "|" + "a" * 64
                else:
                    reader = PacificCompanyRegister(country)
                local = {country: (reader, None, "", {alias: ref})}
                items = [{"id": f"watch:{alias}:{state.lower()}", "subject": f"{alias} · {state}",
                          "received_at": "2099-03-01T00:00:00+00:00"} for state in ("Registered", "Removed")]
                data = {"schema": 1, "country": country, "organization": "office", "environment": "prod",
                        "case_binding": [alias, reader.binding(ref)], "items": items}
                file = Path(directory) / "feed.json"
                file.write_text(json.dumps(data), encoding="utf-8")
                self.assertEqual(len(BellExport(file, company_providers=local).read()["items"]), 2)
                with self.assertRaises(ValueError):
                    BellExport(file)
                local[country][3][alias] = ref.replace("EXAMPLE COMPANY", "OTHER COMPANY")
                with self.assertRaises(ValueError):
                    BellExport(file, company_providers=local)

                local[country][3][alias] = ref
                items[1]["subject"] = items[0]["subject"]
                file.write_text(json.dumps(data), encoding="utf-8")
                with self.assertRaises(ValueError):
                    BellExport(file, company_providers=local)

    @unittest.skipUnless(find_spec("bs4"), "Install beautifulsoup4 for the HTML capture test")
    def test_saved_company_haus_original_and_updated_capture(self):
        number, name = "00000000", "EXAMPLE COMPANY LIMITED"
        html = f"""<html><head><title>Entity Search</title></head><body><a href="{GUIDE}">Search</a>
            <form id="viewInstanceForm" action="/sb-master/viewInstance/update.html"><div class="appPagerBanner">1 Results</div>
            <div class="registerItemSearch-results-page-line"><abbr class="appBadgeCompanies">COM</abbr>
            <a class="appItemSearchResult">{name} ({number})</a>
            <div class="Status"><span class="appMinimalValue">Registered</span></div>
            <div class="RegistrationDate"><span class="appMinimalValue">07-Feb-2099</span></div></div></form></body></html>"""
        with TemporaryDirectory() as directory:
            reader = SolomonCompanyRegister(directory)
            def save(document):
                raw = document.encode()
                digest = sha256(raw).hexdigest()
                p = Path(directory) / (digest + ".html")
                p.write_bytes(raw)
                return f"{number}|{name}|{digest}", p

            selected, p = save(html)
            changed, _ = save(html.replace("Registered", "Removed"))
            self.assertEqual(reader.binding(selected), reader.binding(changed))
            self.assertEqual(reader.status(changed)["state"], "Removed")
            self.assertEqual(reader.status(selected)["registration_date"], "2099-02-07")
            p.write_text("changed", encoding="utf-8")
            with self.assertRaises(SubmissionStatusError):
                reader.status(selected)
            for bad in (html.replace("1 Results", "2 Results"), html.replace(GUIDE, "https://example.invalid/"),
                        html.replace("Entity Search", "Document"), html.replace("COM</abbr>", "BN</abbr>")):
                with self.assertRaises(SubmissionStatusError):
                    reader.status(save(bad)[0])
