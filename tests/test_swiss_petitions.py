"""Synthetic Curia Vista responses for the petition type and decision-date rules."""

import unittest
from unittest.mock import patch
from uuid import UUID

from adapters.submission_status import SubmissionStatusError
from adapters.swiss_petitions import SOURCE, SwissPetition


def petition():
    number = 10002000
    bill_id = str(UUID(int=1))
    resolutions = [{"Council": council, "Language": "DE", "IdBill": bill_id,
                    "ResolutionText": "Keine Folge gegeben", "ResolutionDate": f"/Date({day * 86_400_000})/"}
                   for council, day in ((2, 1), (1, 2))]
    return {"ID": number, "Language": "DE", "BusinessType": 10, "BusinessTypeName": "Petition",
            "BusinessStatus": 229, "BusinessStatusText": "Erledigt",
            "Bills": {"results": [{"ID": bill_id, "BusinessNumber": number, "Language": "DE",
                                   "Resolutions": {"results": resolutions}}]}}


def read(row):
    with patch("adapters.swiss_petitions.public_json", return_value={"d": row}):
        return SwissPetition().status("10002000")


class SwissPetitions(unittest.TestCase):
    def test_published_status_and_matching_outcome(self):
        result = read(petition())
        self.assertEqual(result["state"], "Erledigt")
        self.assertEqual(result["source"], SOURCE)
        self.assertEqual(result["decision_date"], "1970-01-03")
        self.assertRegex(result["retrieved_on"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertEqual(result["events"], [])

    def test_other_business_and_language_rejected(self):
        for change in ({"ID": 10002001}, {"BusinessType": 5}, {"BusinessTypeName": "Motion"}, {"Language": "FR"}):
            with self.subTest(change=change), self.assertRaises(SubmissionStatusError):
                read(petition() | change)

    def test_other_chamber_outcomes_and_mismatched_bill_omit_date(self):
        for change in ({"Council": 2}, {"ResolutionText": "Beratung verschoben"},
                       {"IdBill": str(UUID(int=2))}, {"Language": "FR"},
                       {"ResolutionDate": "/Date(86400001)/"}):
            row = petition()
            row["Bills"]["results"][0]["Resolutions"]["results"][1].update(change)
            with self.subTest(change=change):
                self.assertNotIn("decision_date", read(row))

    def test_partial_history_and_status_update_produce_no_decision(self):
        row = petition()
        row["Bills"]["results"][0]["Resolutions"]["__next"] = "another page"
        self.assertNotIn("decision_date", read(row))
        row = petition()
        row.update(BusinessStatus=204, BusinessStatusText="Zugewiesen an die behandelnde Kommission",
                   BusinessStatusDate="/Date(86400000)/")
        self.assertNotIn("decision_date", read(row))
