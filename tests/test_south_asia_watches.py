import unittest
from unittest.mock import Mock

from adapters.provider_status import ProviderStatuses, ProviderStatusError
from public_case_watch import MALDIVES_APPEALS, SRI_LANKA_RTI_ORDER


class SouthAsiaWatches(unittest.TestCase):
    def watch(self, country, reference, result):
        providers = ProviderStatuses(None, {})
        adapter = Mock()
        adapter.status.return_value = result
        providers.providers[country] = (adapter, ValueError, "public register", {"my-case": reference})
        return providers.status(country, "my-case", watch=True)

    def test_maldives_binds_register_and_normalizes_default_completed(self):
        number = "TAT-CA-G/2099/999"
        completed = {"state": MALDIVES_APPEALS["completed"]}
        first = self.watch("mv", number, completed)
        self.assertEqual(first, self.watch("mv", "completed:" + number, completed))
        other = self.watch("mv", "ongoing:" + number, {"state": MALDIVES_APPEALS["ongoing"]})
        self.assertNotEqual(first["binding"], other["binding"])
        self.assertNotEqual(first["binding"], self.watch("mv", number.replace("999", "888"), completed)["binding"])
        self.assertNotEqual(first["code"], other["code"])
        with self.assertRaises(ProviderStatusError):
            self.watch("mv", "ongoing:" + number, completed)

    def test_sri_lanka_binds_article_appeal_and_decision_date(self):
        reference = "999999|999/2099"
        result = {"state": SRI_LANKA_RTI_ORDER, "decision_date": "2099-02-03"}
        observed = self.watch("lk", reference, result)
        self.assertEqual(set(observed), {"country", "environment", "binding", "code"})
        for changed_ref, changed_date in [("888888|999/2099", "2099-02-03"),
                                          ("999999|888/2099", "2099-02-03"), (reference, "2099-02-04")]:
            self.assertNotEqual(observed["binding"], self.watch("lk", changed_ref, dict(result, decision_date=changed_date))["binding"])
