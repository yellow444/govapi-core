"""Synthetic NaCC register and detail fixtures. No third-party case references."""

from importlib.util import find_spec
import unittest
from unittest.mock import patch

from adapters.namibia_merger import HEADERS, NamibiaMerger, REGISTERS
from adapters.submission_status import SubmissionStatusError


CASE = "2099JAN9999MER"
RECEIVED = "Monday, 01 Jan 2024"
DECIDED = "Thursday, 04 Jan 2024"
GRANT = "The Commission resolved to approve without conditions the proposed transaction."


def entry(section, received, decision):
    path = f"/mergers-and-acquisitions/{section}/{CASE.lower()}"
    link = f'<a href="{path}">{CASE}</a>'
    return "<tr>" + "".join(f"<td>{s}</td>" for s in (link, received, decision, "", "", "", "", link)) + "</tr>"


def register(rows):
    head = "".join(f"<th>{s}</th>" for s in HEADERS)
    return f'<table id="datatable" class="mergers"><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>'


def detail(description, decision):
    return f"""<main><h1>Case No: {CASE}</h1><table class="merger-table">
      <tr><td class="strong">Date Received:</td><td>{RECEIVED}</td></tr>
      <tr><td class="strong">Determination:</td><td>{decision}</td></tr></table>
      <p><b>Description of transaction:</b> {description}</p></main>"""


def pages(section):
    decision = DECIDED if section == "determined" else ""
    description = GRANT if decision else "The proposed transaction concerns a fictional business."
    return {REGISTERS[s]: register(entry(s, RECEIVED, decision) if s == section else "") for s in REGISTERS} | {
        f"/mergers-and-acquisitions/{section}/{CASE.lower()}": detail(description, decision)}


def read(fixtures):
    with patch("adapters.namibia_merger.fetch", side_effect=fixtures.__getitem__):
        return NamibiaMerger().status(CASE)


@unittest.skipUnless(find_spec("bs4"), "Install the Namibia HTML parser to run these fixtures.")
class NamibiaMergerTest(unittest.TestCase):
    def test_dates_and_scope(self):
        for section, state in (("undetermined", "Under investigation"), ("determined", "Approved without conditions")):
            result = read(pages(section))
            self.assertEqual(result["state"], state)
            self.assertEqual(result["received_date"], "2024-01-01")
            self.assertEqual(result.get("decision_date"), "2024-01-04" if section == "determined" else None)
            self.assertEqual(result["events"], [])
            self.assertNotIn(CASE, str(result))

    def test_refuses_ambiguous_records_and_wrong_links(self):
        for duplicate_section in REGISTERS:
            fixtures = pages("determined")
            rows = entry(duplicate_section, RECEIVED, DECIDED)
            fixtures[REGISTERS[duplicate_section]] = register(rows * (2 if duplicate_section == "determined" else 1))
            with self.assertRaises(SubmissionStatusError):
                read(fixtures)
        fixtures = pages("determined")
        path = REGISTERS["determined"]
        fixtures[path] = fixtures[path].replace('href="/mergers-', 'href="https://example.invalid/mergers-')
        with self.assertRaises(SubmissionStatusError):
            read(fixtures)

    def test_detail_must_match_and_evidence_must_belong_to_transaction(self):
        for section, old, new in (
            ("determined", CASE, "other case"),
            ("determined", RECEIVED, DECIDED),
            ("determined", GRANT, "The proposed transaction concerns a business.</p><p>" + GRANT),
            ("determined", "</main>", "<p><b>Description of transaction:</b>Other account</p></main>"),
            ("undetermined", "The proposed transaction concerns a fictional business.", GRANT),
            ("undetermined", "Determination:</td><td></td>", f"Determination:</td><td>{DECIDED}</td>"),
        ):
            with self.subTest(section=section, old=old):
                fixtures = pages(section)
                path = f"/mergers-and-acquisitions/{section}/{CASE.lower()}"
                fixtures[path] = fixtures[path].replace(old, new)
                with self.assertRaises(SubmissionStatusError):
                    read(fixtures)

    def test_invalid_dates_and_partial_reference(self):
        for old, new in ((DECIDED, "Monday, 04 Jan 2024"), (DECIDED, "Sunday, 31 Dec 2023")):
            fixtures = {p: html.replace(old, new) for p, html in pages("determined").items()}
            with self.assertRaises(SubmissionStatusError):
                read(fixtures)
        with patch("adapters.namibia_merger.fetch") as fetch:
            with self.assertRaises(ValueError):
                NamibiaMerger().status(CASE[:-1])
            fetch.assert_not_called()
