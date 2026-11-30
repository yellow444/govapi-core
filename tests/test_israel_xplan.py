import json
import unittest
from unittest.mock import patch

from adapters.israel_xplan import XplanStage
from adapters.submission_status import SubmissionStatusError


class XplanTests(unittest.TestCase):
    @patch("adapters.israel_xplan.subprocess.run")
    def test_fixed_plan_requires_one_matching_stage(self, fetch):
        plan = "000-" + "1" * 7
        stage = {"attributes": {"pl_number": plan, "internet_short_status": "פרסום אישור"}}
        fetch.return_value.stdout = json.dumps({"features": [stage]}).encode()
        self.assertEqual(XplanStage().status(plan)["state"], "Approval notice published")
        for data in ({"features": [stage, stage]}, {"features": [stage], "exceededTransferLimit": True},
                     {"features": [{"attributes": dict(stage["attributes"], pl_number="000-" + "2" * 7)}]}):
            fetch.return_value.stdout = json.dumps(data).encode()
            with self.assertRaises(SubmissionStatusError):
                XplanStage().status(plan)
