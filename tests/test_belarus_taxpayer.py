import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from adapters.belarus_taxpayer import BelarusTaxpayer, active_record, binding, selector
from adapters.submission_status import SubmissionStatusError
from public_case_watch import BY_ACTIVE, BY_SOURCE, BY_URL
from serve import BellExport

NAME, UNP, DAY = "Example Test Organization", "999999997", "2000-02-29"
REF = "|".join((UNP, NAME, DAY))
ROW = {"vunp": UNP, "vnaimp": NAME, "dreg": DAY, "ckodsost": "1", "vkods": "Действующий",
       "vpadres": "Private test address", "dlikv": None}


class BelarusTaxpayerTests(TestCase):
    def test_exact_record_exposes_only_active_registration(self):
        expected = {"state": BY_ACTIVE, "registration_date": DAY, "retrieval": "live",
                    "source": BY_SOURCE, "source_url": BY_URL, "events": []}
        self.assertEqual(active_record(json.dumps({"row": ROW}).encode(), UNP, NAME, DAY), expected)
        for key in ("vunp", "vnaimp", "dreg", "ckodsost", "vkods"):
            data = {"row": {**ROW, key: "another"}}
            with self.subTest(key=key), self.assertRaises(SubmissionStatusError):
                active_record(json.dumps(data).encode(), UNP, NAME, DAY)
        for raw in (b"[]", b'{"row":null}', b'{"row":{},"row":{}}', b"x"*33000):
            with self.subTest(), self.assertRaises(SubmissionStatusError):
                active_record(raw, UNP, NAME, DAY)

    def test_selector_and_response_type(self):
        for other in (REF.replace(UNP, "https://example.test/"), REF.replace(DAY, "2099-02-29"),
                      REF.replace(NAME, "Example|Other"), REF.replace(NAME, "Example\nTest")):
            with self.subTest(), self.assertRaises(ValueError):
                selector(other)
        self.assertNotEqual(binding(REF), binding(REF.replace(NAME, NAME + " Ltd")))
        with patch("adapters.belarus_taxpayer.HTTPSConnection") as factory:
            connection = factory.return_value
            response = connection.getresponse.return_value
            response.status = 302
            with self.assertRaises(SubmissionStatusError):
                BelarusTaxpayer().status(REF)
            connection.request.assert_called_once_with("GET", f"/api/grp-public/data?unp={UNP}&charset=UTF-8&type=json",
                                                       headers={"Accept": "application/json"})
            response.read.assert_not_called()
            connection.close.assert_called_once()

    def test_archived_registration_is_bound_on_restart(self):
        with TemporaryDirectory() as private:
            path = Path(private) / "feed.json"
            provider = (BelarusTaxpayer(), None, "", {"my-taxpayer": REF})
            item = {"id": f"grp-taxpayer:my-taxpayer:{DAY}", "subject": f"my-taxpayer · {BY_ACTIVE}",
                    "received_at": "2021-08-03T10:00:00+00:00"}
            feed = {"schema": 1, "country": "by", "organization": "office", "environment": "prod",
                    "source": BY_SOURCE, "source_url": BY_URL, "case_binding": ["my-taxpayer", binding(REF)]}
            path.write_text(json.dumps({**feed, "items": [item]}), encoding="utf-8")
            self.assertEqual(BellExport(path, by_provider=provider).read()["items"], [item])
            with self.assertRaises(ValueError):
                BellExport(path)
            for change in ({"subject": "Deregistered"}, {"id": item["id"].replace(DAY, "2000-03-01")}):
                path.write_text(json.dumps({**feed, "items": [{**item, **change}]}), encoding="utf-8")
                with self.assertRaises(ValueError):
                    BellExport(path, by_provider=provider)
