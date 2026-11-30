import json
import unittest

from adapters.submission_status import SubmissionStatusError
from adapters.taiwan_join import LIMIT, TaiwanJoin, proposal_status
from public_case_watch import JOIN_SOURCE, JOIN_STATES


class TaiwanJoinTests(unittest.TestCase):
    proposal_id = "-".join("a" * length for length in (8, 4, 4, 4, 12))

    def page(self, **fields):
        obj = {"id": self.proposal_id, "isPublic": "Y", "entranceType": "ey", "status": "Completed",
               "govResponses": [], "proposer": {"name": "private author"}, **fields}
        return ("<script>\nvar idea = JSON.parse(" + json.dumps(json.dumps(obj)) + ");\n</script>").encode()

    def test_agency_date_in_taipei_and_privacy(self):
        published = {"ideaId": self.proposal_id, "isReady": True, "responseTime": 1704124800000,
                     "responseUserName": "private staff"}
        rows = [dict(published, responseTime=1704000000000), dict(published, isReady=False,
                responseTime=1800000000000), published]
        self.assertEqual(proposal_status(self.page(govResponses=rows), self.proposal_id),
                         {"state": JOIN_STATES[1], "latest_response_date": "2024-01-02", "source": JOIN_SOURCE,
                          "events": []})

    def test_closed_endorsement(self):
        self.assertEqual(proposal_status(self.page(status="SecondFailed", endorseCount=4, endorseGoal=5),
                                         self.proposal_id), {"state": JOIN_STATES[0], "events": [], "source": JOIN_SOURCE})

    def test_unavailable_for_private_foreign_ambiguous_or_unknown(self):
        row = {"ideaId": self.proposal_id, "isReady": True, "responseTime": 1704124800000}
        pages = (self.page(id="other"), self.page(isPublic="N"), self.page(entranceType="local"), self.page(),
                 self.page(status="Other", govResponses=[row]), self.page(govResponses=[dict(row, ideaId="other")]),
                 self.page(govResponses=[dict(row, responseTime=True)]), self.page(govResponses=[dict(row, isReady=False)]),
                 self.page(status="SecondFailed", endorseCount=5, endorseGoal=5),
                 self.page(govResponses=[row]) * 2, b" " * (LIMIT + 1))
        for i, page in enumerate(pages):
            with self.subTest(i=i), self.assertRaises(SubmissionStatusError):
                proposal_status(page, self.proposal_id)
        with self.assertRaises(ValueError):
            TaiwanJoin().status("https://other.example/")
