from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock
import json
import unittest

from adapters.bahamas_central_bank import BahamasSupervisedInstitution, SECTIONS, binding, read_section, selector
from adapters.submission_status import SubmissionStatusError
from public_case_watch import BS_EDITION, BS_STATES
from serve import BellExport


def table(section, rows):
    page, _, title = SECTIONS[section]
    headers = ["CENTRAL BANK OF THE BAHAMAS", "Supervised Financial Institutions", title]
    if section == "electronic-money":
        headers.append("Service Provider")
    rows = [("Master Code", "Name", "PO Box", "Telephone"), *rows]
    grid = [f"{key:<16}{name:<50}{box:<14}{phone}" for key, name, box, phone in rows]
    return "\n".join([*headers, *grid, f"Page {page}    Please refer to the latest", "version of this document"])


class BahamasRegisterTests(unittest.TestCase):
    def test_two_sections_and_wrapped_liquidation_annotation(self):
        name = "EXAMPLE CO-OPERATIVE"
        rows = [("FCU0000", name + " [In", "EXAMPLE", "EXAMPLE"), ("", "Liquidation]", "", "")]
        doc = table("credit-union", rows)
        result = read_section(doc, "credit-union", "FCU0000", name)
        self.assertEqual((result["state"], result["register_as_of"]), (BS_STATES["credit-union-in-liquidation"], BS_EDITION))
        self.assertNotIn(name, str(result))
        plain = table("credit-union", [("FCU0000", name, "EXAMPLE", "EXAMPLE")])
        self.assertEqual(read_section(plain, "credit-union", "FCU0000", name)["state"], BS_STATES["credit-union"])
        other = table("electronic-money", [("PSP0000", "EXAMPLE MONEY", "EXAMPLE", "EXAMPLE")])
        self.assertEqual(read_section(other, "electronic-money", "PSP0000", "EXAMPLE MONEY")["state"], BS_STATES["electronic-money"])
        for raw in (table("credit-union", rows + rows), doc.replace("Supervised Financial Institutions", "Example"),
                    doc.replace("FCU0000", "PSP0000"), doc.replace("Liquidation]", "Resolution]"), other):
            with self.assertRaises(SubmissionStatusError):
                read_section(raw, "credit-union", "FCU0000", name)
        with self.assertRaises(ValueError):
            selector("credit-union|PSP0000|EXAMPLE")
        with self.assertRaises(SubmissionStatusError):
            read_section(plain, "credit-union", "FCU0000", "DIFFERENT CO-OPERATIVE")

    def test_unrecognized_edition_is_rejected(self):
        with TemporaryDirectory() as tmp:
            f = Path(tmp) / "edition.pdf"
            reader = BahamasSupervisedInstitution(f)
            with self.assertRaises(SubmissionStatusError):
                reader.status("credit-union|FCU0000|EXAMPLE")
            f.write_bytes(b"%PDF-1.4 synthetic")
            with self.assertRaises(SubmissionStatusError):
                reader.status("credit-union|FCU0000|EXAMPLE")

    def test_forged_qualifier_or_as_of_date_cannot_change_archived_meaning(self):
        ref = "credit-union|FCU0000|EXAMPLE"
        reader = Mock()
        reader.status.return_value = {"state": BS_STATES["credit-union"], "register_as_of": BS_EDITION}
        provider = (reader, None, "", {"my-record": ref})
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "archive.json"
            item = {"received_at": "2099-02-17T12:34:56+00:00"}
            feed = {"schema": 1, "country": "bs", "environment": "prod", "organization": "office",
                    "case_binding": ["my-record", binding(ref)], "items": [item]}
            def original(kind, day):
                item.update(id=f"cbob:my-record:{kind}.{day}", subject=f"my-record · {BS_STATES[kind]}")
                path.write_text(json.dumps(feed), encoding="utf8")
                return BellExport(path, bs_provider=provider)

            self.assertEqual(len(original("credit-union", BS_EDITION).read()["items"]), 1)
            for kind, day in (("credit-union-in-liquidation", BS_EDITION), ("credit-union", "2026-10-24")):
                with self.assertRaises(ValueError):
                    original(kind, day)
