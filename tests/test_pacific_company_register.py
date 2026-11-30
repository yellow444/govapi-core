from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from adapters.pacific_company_register import PacificCompanyRegister, matching_status, select_company
from adapters.submission_status import SubmissionStatusError
from serve import BellExport


class PacificCompanyTests(unittest.TestCase):
    def test_company_identity_complete_page_and_public_date(self):
        name = "EXAMPLE COMPANY LIMITED"
        for country, number, title, date in (("pg", "1-0", name + " 1-0", "07/02/2099"),):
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
        for country, number in (("pg", "1-0"),):
            with self.subTest(country=country), TemporaryDirectory() as directory:
                alias = "my-company"
                ref = number + "|EXAMPLE COMPANY LIMITED"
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
                local[country][3][alias] = ref + " OTHER"
                with self.assertRaises(ValueError):
                    BellExport(file, company_providers=local)
                local[country][3][alias] = ref
                items[1]["subject"] = items[0]["subject"]
                file.write_text(json.dumps(data), encoding="utf-8")
                with self.assertRaises(ValueError):
                    BellExport(file, company_providers=local)
