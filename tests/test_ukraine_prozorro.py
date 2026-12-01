import unittest
from unittest.mock import patch

from adapters.ukraine_prozorro import ProcurementComplaint


TENDER_ID = "a" * 32
COMPLAINT_ID = "b" * 32


class UkraineProzorroTest(unittest.TestCase):
    @patch("adapters.ukraine_prozorro.public_json")
    def test_satisfied_complaint_maps_submission_and_decision_milestones(self, public_json):
        public_json.return_value = {
            "data": {
                "id": COMPLAINT_ID,
                "type": "complaint",
                "status": "satisfied",
                "dateSubmitted": "2026-12-01T10:15:00+02:00",
                "dateDecision": "2026-12-02T11:30:00+02:00",
                "author": {"name": "Synthetic complainant"},
                "documents": [{"title": "Synthetic attachment"}],
            }
        }

        result = ProcurementComplaint().status(f"{TENDER_ID}/{COMPLAINT_ID}")

        public_json.assert_called_once_with(
            "public-api.prozorro.gov.ua",
            f"/api/2.5/tenders/{TENDER_ID}/complaints/{COMPLAINT_ID}",
        )
        self.assertEqual(result, {
            "state": "satisfied",
            "events": [
                {"type": "Complaint submitted", "timestamp": "2026-12-01T08:15:00+00:00"},
                {"type": "Complaint decision recorded", "timestamp": "2026-12-02T09:30:00+00:00"},
            ],
        })

    @patch("adapters.ukraine_prozorro.public_json")
    def test_cancelled_complaint_maps_cancellation_milestone(self, public_json):
        public_json.return_value = {
            "data": {
                "id": COMPLAINT_ID,
                "type": "complaint",
                "status": "cancelled",
                "dateCanceled": "2026-12-03T12:45:00+02:00",
            }
        }

        result = ProcurementComplaint().status(f"{TENDER_ID}/{COMPLAINT_ID}")

        self.assertEqual(result, {
            "state": "cancelled",
            "events": [
                {"type": "Complaint cancellation recorded", "timestamp": "2026-12-03T10:45:00+00:00"},
            ],
        })

    @patch("adapters.ukraine_prozorro.public_json")
    def test_complaint_without_milestone_dates_has_no_events(self, public_json):
        public_json.return_value = {"data": {"id": COMPLAINT_ID, "type": "complaint", "status": "pending"}}

        result = ProcurementComplaint().status(f"{TENDER_ID}/{COMPLAINT_ID}")

        self.assertEqual(result, {"state": "pending", "events": []})


if __name__ == "__main__":
    unittest.main()
