from datetime import date
import unittest
from unittest.mock import patch
from uuid import uuid4
from xml.etree import ElementTree as ET

from adapters.hong_kong_planning import SubmissionStatusError, decision_from_report
from adapters.hong_kong_planning import HongKongPlanningDecision, binding, matches_quarter
from public_case_watch import HK_DECISIONS, PUBLIC_STATES


class HongKongPlanningTests(unittest.TestCase):
    def setUp(self):
        self.case = "A/FIXTURE/" + uuid4().hex.upper()
        self.root = ET.Element("Planning_Applications")
        self.section = ET.SubElement(self.root, "S16")

    def row(self, outcome, stamp, field="Decision_ENG", section=None, number=None):
        row = ET.SubElement(self.section if section is None else section, "Application")
        ET.SubElement(row, "ApplicationNo").text = number or self.case
        ET.SubElement(row, "Decision_Date").text = stamp
        ET.SubElement(row, field).text = outcome
        ET.SubElement(row, "Address_Land_Lot_ENG").text = "private fixture text"
        return row

    def read(self):
        return decision_from_report(ET.tostring(self.root), 2026, 2, "S16", self.case)

    def test_history_across_years_and_sections(self):
        review = ET.SubElement(self.root, "S17")
        ET.SubElement(self.root, "S12A")
        self.row("Rejected", "20/12/2025")
        self.row("Deferred", "01/12/2025")
        self.row("Deferred", "01/12/2025")
        first = ET.tostring(self.root)
        self.section.clear()
        empty = ET.tostring(self.root)
        self.row("Approved", "01/04/2026", section=review)
        reports = {(2025, 4): first, (2026, 1): empty, (2026, 2): ET.tostring(self.root)}
        ref = f"2025-Q4..2026-Q2|{self.case}"
        with patch("adapters.hong_kong_planning.read_report", side_effect=lambda y, q: reports[y, q]):
            result = HongKongPlanningDecision().status(ref)
        self.assertEqual([(m["section"], m["status"]) for m in result["history"]],
                         [("S16", "Deferred"), ("S16", "Rejected"), ("S17", "Approved")])
        self.assertEqual(result["state"], "Approved")
        self.assertEqual(binding(ref), binding(ref.replace("2026-Q2", "2025-Q4")))
        self.assertTrue(matches_quarter(ref, "2026-04-01", "S17"))
        self.assertFalse(matches_quarter(ref, "2026-07-01", "S17"))
        self.assertFalse(matches_quarter(ref, "2026-04-01"))

    def test_history_rejects_bad_ranges_and_incomplete_reports(self):
        adapter = HongKongPlanningDecision()
        for end in ("2025-Q4", "2028-Q1"):
            with self.assertRaises(ValueError):
                adapter.status(f"2026-Q1..{end}|{self.case}")
        self.row("Approved", "08/05/2026")
        with patch("adapters.hong_kong_planning.read_report", return_value=ET.tostring(self.root)):
            with self.assertRaises(SubmissionStatusError):
                adapter.status(f"2026-Q2..2026-Q2|{self.case}")

    def test_watch_scope(self):
        ref = f"2026-Q2|S16|{self.case}"
        self.assertTrue(matches_quarter(ref, "2026-06-30"))
        self.assertFalse(matches_quarter(ref, "2026-07-01"))
        self.assertNotEqual(binding(ref), binding(ref.replace("S16", "S17")))
        self.assertNotEqual(binding(ref), binding(ref.replace("Q2", "Q3")))
        self.assertCountEqual(PUBLIC_STATES["hk"].values(), HK_DECISIONS)

    def test_latest_result_in_matching_section_only(self):
        self.row("Approved with condition(s)", "18/06/2026")
        self.row("Deferred", "08/05/2026", field="Decision")
        self.row("Rejected", "19/06/2026", section=ET.SubElement(self.root, "S17"))
        self.row("Rejected", "19/06/2026", number="different")
        self.assertEqual(self.read(), {"state": "Approved with condition(s)", "events": [],
                                       "decision_date": date(2026, 6, 18).isoformat()})

    def test_legacy_and_conflicting_duplicate(self):
        self.row("Deferred", "04/06/2026", field="Decision")
        self.assertEqual(self.read()["state"], "Deferred")
        self.row("Rejected", "04/06/2026")
        with self.assertRaises(SubmissionStatusError):
            self.read()

    def test_rejects_unrecognized_latest_outcome_and_out_of_quarter_date(self):
        self.row("Approved", "07/04/2026")
        row = self.row("Unknown new status", "08/04/2026")
        with self.assertRaises(SubmissionStatusError):
            self.read()
        row.find("Decision_Date").text = "03/07/2026"
        with self.assertRaises(SubmissionStatusError):
            self.read()
