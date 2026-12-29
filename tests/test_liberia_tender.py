import gzip
import json
import unittest
from unittest.mock import patch

from adapters.liberia_award import LiberiaAward, read_tender
from adapters.submission_status import SubmissionStatusError


class LiberiaTenderTests(unittest.TestCase):
    def setUp(self):
        stamp = "2026-12-01T14:00:00Z"
        self.tender = {"id": "303292", "status": "active", "tenderPeriod": {"endDate": stamp},
                       "description": "Works", "mainProcurementCategory": "works",
                       "submissionMethod": ["written"], "items": [],
                       "procurementMethod": "open", "procurementMethodDetails": "Open bidding",
                       "hasEnquiries": False, "awardPeriod": {"startDate": stamp},
                       "value": {"amount": 20000, "currency": "USD"}, "numberOfTenderers": 0,
                       "enquiryPeriod": {"startDate": "2026-11-30T14:00:00Z", "endDate": stamp},
                       "documents": [{"id": "2", "title": "Scope"}, {"id": "1"}],
                       "amendments": [{"id": "303292 - 123", "date": stamp,
                                       "releaseID": "ocds-dwjm7l-303292-123-tenderAmendment"}]}
        self.release = {"ocid": "ocds-dwjm7l-303292", "tag": ["compiled"], "initiationType": "tender",
                        "buyer": {"id": "1755", "name": "NIMBA COUNTY ADMINISTRATION"},
                        "date": stamp, "tender": self.tender}

    def test_project_budget_comparison(self):
        project = {"projectID": "MOA/SUP/RB/002/2026", "amount": {"amount": 50000, "currency": "USD"}}
        self.release["planning"] = {"budget": project}
        self.tender["value"]["amount"] = 0
        details = read_tender(self.release)["tender"]
        self.assertEqual(details["project_id"], project["projectID"])
        self.assertEqual(details["budget"], project["amount"])
        self.assertIs(details["budget_matches_value"], False)
        project["amount"]["amount"] = 0
        self.assertIs(read_tender(self.release)["tender"]["budget_matches_value"], True)
        project["amount"]["currency"] = "LRD"
        self.assertIsNone(read_tender(self.release)["tender"]["budget_matches_value"])
        del self.release["planning"]
        details = read_tender(self.release)["tender"]
        for field in ("project_id", "budget", "budget_matches_value"):
            self.assertIsNone(details[field])

    def test_missing_deadline_and_status(self):
        for field in ("tenderPeriod", "status", "value", "enquiryPeriod", "submissionMethod", "items"):
            del self.tender[field]
        result = read_tender(self.release)
        self.assertEqual(result["state"], "status not published")
        for field in ("deadline", "value", "enquiry_period", "enquiry_period_valid", "eligibility_criteria",
                      "submission_method", "items"):
            self.assertIsNone(result["tender"][field])

    def test_procurement_details(self):
        baseline = read_tender(self.release)
        details = baseline["tender"]
        self.assertEqual(details["buyer"], self.release["buyer"])
        self.assertEqual(details["procurement_method"], "open")
        self.assertEqual(details["procurement_method_details"], "Open bidding")
        self.assertIs(details["has_enquiries"], False)
        self.assertEqual(details["award_period"], {"startDate": self.release["date"]})
        self.tender["hasEnquiries"] = True
        self.assertNotEqual(read_tender(self.release)["observation"], baseline["observation"])
        self.tender["hasEnquiries"] = 0
        with self.assertRaises(ValueError):
            read_tender(self.release)

    def test_missing_procurement_details(self):
        del self.release["buyer"]
        for field in ("procurementMethod", "procurementMethodDetails", "hasEnquiries", "awardPeriod"):
            del self.tender[field]
        details = read_tender(self.release)["tender"]
        for field in ("buyer", "procurement_method", "procurement_method_details", "has_enquiries", "award_period"):
            self.assertIsNone(details[field])

    def test_exact_lookup_and_metadata(self):
        raw = gzip.compress(json.dumps(self.release).encode())
        with patch("adapters.liberia_award.download_archive", return_value=raw):
            result = LiberiaAward(None).status("303292")
        self.assertEqual(result["tender"]["amendments"], self.tender["amendments"])
        self.tender["documents"].reverse()
        self.assertEqual(result["observation"], read_tender(self.release)["observation"])
        self.tender["documents"][1]["title"] = "Revised scope"
        self.assertNotEqual(result["observation"], read_tender(self.release)["observation"])

    def test_tenderer_presence_and_order(self):
        baseline = read_tender(self.release)
        self.assertIsNone(baseline["tender"]["tenderers"])
        self.assertEqual(baseline["tender"]["number_of_tenderers"], 0)
        self.tender["tenderers"] = []
        self.assertNotEqual(baseline["observation"], read_tender(self.release)["observation"])
        self.tender["tenderers"] = [{"id": "2", "name": "B"}, {"id": "1", "name": "A"}]
        with self.assertRaises(ValueError):
            read_tender(self.release)
        self.tender["numberOfTenderers"] = 2
        result = read_tender(self.release)
        self.tender["tenderers"].reverse()
        self.assertEqual(result["observation"], read_tender(self.release)["observation"])
        self.tender["enquiryPeriod"]["endDate"] = "2026-11-29T14:00:00Z"
        self.assertFalse(read_tender(self.release)["tender"]["enquiry_period_valid"])

    def test_multiple_awards_and_stable_order(self):
        award = {"id": "1670", "status": "active", "date": self.release["date"],
                 "suppliers": [{"id": "1195", "name": "First"}, {"id": "1196", "name": "Second"}],
                 "value": {"amount": 299999.72, "currency": "USD"}}
        self.release["awards"] = [award, {**award, "id": "1669", "suppliers": [{"id": "1200", "name": "Third"}]}]
        result = read_tender(self.release)
        self.assertEqual([row["id"] for row in result["tender"]["awards"]], ["1669", "1670"])
        self.release["awards"].reverse()
        award["suppliers"].reverse()
        self.assertEqual(result["observation"], read_tender(self.release)["observation"])
        self.release["awards"].append(award)
        with self.assertRaises(ValueError):
            read_tender(self.release)

    def test_reject_ambiguous_mismatched_and_truncated_archives(self):
        raw = json.dumps(self.release).encode()
        self.tender["id"] = "303293"
        for data in (gzip.compress(raw + b"\n" + raw), gzip.compress(json.dumps(self.release).encode()),
                     gzip.compress(raw)[:-4]):
            with patch("adapters.liberia_award.download_archive", return_value=data):
                with self.assertRaises(SubmissionStatusError):
                    LiberiaAward(None).status("303292")
