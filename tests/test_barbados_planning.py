import unittest
from unittest.mock import patch

from adapters.barbados_planning import BarbadosPlanning, SOURCE
from adapters.submission_status import SubmissionStatusError
from public_case_watch import PUBLIC_LABELS


class BarbadosPlanningTests(unittest.TestCase):
    reference = "9999/12/2099A"
    received = "2099-02-03T04:00:00.000Z"

    def result(self, **changes):
        row = {"referenceNo": self.reference, "status": "SUBMITTED", "fileType": "Formal Application",
               "dateReceived": self.received, "location": "synthetic address", "primaryContact": "synthetic name",
               "description": "synthetic description", "coordinates": {"latitude": 0, "longitude": 0}}
        row.update(changes)
        return {"total": 1, "query": self.reference.replace("/", "_"), "data": [row]}

    def test_public_status_and_receipt_only(self):
        for spelling, expected in (("SUBMITTED", "Submitted"), ("Submitted", "Submitted"),
                                   ("PERMITTED", "Permitted"), ("Permitted", "Permitted")):
            with self.subTest(spelling=spelling), patch("adapters.barbados_planning.public_json",
                         return_value=self.result(status=spelling)) as fetch:
                status = BarbadosPlanning().status(self.reference.lower())
                self.assertIn(expected, PUBLIC_LABELS["bb"])
                self.assertEqual(status, {"state": expected, "received_at": self.received,
                                          "source": SOURCE, "events": []})
                fetch.assert_called_once_with("registers.townplanning.gov.bb",
                                              "/api/v1/register/search?q=9999%2F12%2F2099A&b=")

    def test_reject_foreign_ambiguous_or_incomplete_records(self):
        good = self.result()
        cases = [dict(good, total=2), dict(good, total=True), dict(good, query="OTHER"), dict(good, data=[]),
                 dict(good, data=good["data"] * 2), self.result(referenceNo="9998/12/2099A"),
                 self.result(fileType="Complaint"), self.result(fileType="Permission to Kill Tree"),
                 self.result(status="Decision issued"), self.result(status=None), self.result(dateReceived=None),
                 self.result(dateReceived="2099-02-30T04:00:00.000Z"), self.result(dateReceived="2099-02-03")]
        for i, payload in enumerate(cases):
            with self.subTest(i=i), patch("adapters.barbados_planning.public_json", return_value=payload):
                with self.assertRaises(SubmissionStatusError):
                    BarbadosPlanning().status(self.reference)

    def test_do_not_search_partial_or_free_text_from_core(self):
        with patch("adapters.barbados_planning.public_json") as fetch:
            for ref in ("planning office", self.reference[:-1], self.reference + "&b=page", "*", "https://other.test"):
                with self.subTest(ref=ref), self.assertRaises(ValueError):
                    BarbadosPlanning().status(ref)
            fetch.assert_not_called()
