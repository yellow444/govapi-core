import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adapters.submission_status import SubmissionStatusError
from adapters.vincent_insurers import HEADERS, NOTICE, TITLE, insurance_binding, read_register
from public_case_watch import VC_INSURANCE
from serve import BellExport


COMPANY = "Example Domestic Insurance Ltd"


def table(heading, names):
    cells = "".join(f"<tr><td>{name}</td></tr>" for name in names)
    return f"<table><thead><tr><th>{heading}</th></tr></thead><tbody>{cells}</tbody></table>"


def notice(tables, term="January 1 to December 31, 2098"):
    return f"<main><h2>{NOTICE}{term}</h2><h2>{TITLE}</h2>{tables}</main>"


class InsuranceRegisterTests(unittest.TestCase):
    def test_matches_only_one_company_in_one_domestic_class(self):
        selected = table(HEADERS["general"], [COMPANY])
        other = table(HEADERS["long-term"], ["Other Company"])
        result = read_register(notice(selected + other), "general", COMPANY)
        self.assertEqual(result["state"], VC_INSURANCE["general"])
        self.assertEqual(result["licence_period_start"], "2098-01-01")
        self.assertEqual(result["licence_period_end"], "2098-12-31")
        self.assertNotIn(COMPANY, str(result))
        for page in (notice(other), notice(selected * 2), notice(table(HEADERS["general"], [COMPANY] * 2)),
                     notice("<h2>Agents</h2>" + selected), notice(selected, "January 1, 2097 to December 31, 2098"),
                     notice(selected.replace(COMPANY, COMPANY + " Holdings"))):
            with self.subTest(), self.assertRaises(SubmissionStatusError):
                read_register(page, "general", COMPANY)

    def test_two_license_years_and_class_bound_after_restart(self):
        reference = "general|" + COMPANY
        local = (None, None, None, {"my-firm": reference})
        with TemporaryDirectory() as directory:
            file = Path(directory) / "export.json"
            items = [{"id": f"vc-general:my-firm:{year}", "subject": f"my-firm · {VC_INSURANCE['general']}",
                      "received_at": f"{year}-02-03T09:00:00+00:00"} for year in ("2098", "2099")]
            feed = {"schema": 1, "country": "vc", "organization": "office", "environment": "prod",
                    "case_binding": ["my-firm", insurance_binding(reference)], "items": items}
            file.write_text(json.dumps(feed), encoding="utf-8")
            self.assertEqual(len(BellExport(file, vc_provider=local).read()["items"]), 2)
            for replacement in ("long-term|" + COMPANY, reference + " Holdings"):
                with self.subTest(), self.assertRaises(ValueError):
                    BellExport(file, vc_provider=(None, None, None, {"my-firm": replacement}))
            for bad_id in ("vc-general:my-firm:2098", "vc-long-term:my-firm:2099", "vc-general:my-firm:invalid"):
                items[1]["id"] = bad_id
                file.write_text(json.dumps(feed), encoding="utf-8")
                with self.subTest(), self.assertRaises(ValueError):
                    BellExport(file, vc_provider=local)
