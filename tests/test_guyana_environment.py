import json
import unittest
from unittest.mock import patch

from adapters.guyana_environment import (
    CATEGORY, HOST, SOURCE, STATE, GuyanaExemptionNotice, check_pdf, confirm_exemption, notice_date,
)
from adapters.submission_status import SubmissionStatusError


ID = "9" * 10
SLUG = "30-days-public-notice-fictional-workshop"
TEXT = ("The project is, therefore, exempt from the requirement to conduct an environmental impact assessment. "
        "Any person who may be affected by the proposed project may lodge an appeal against the agency's "
        "decision (EIA not required) within thirty (30) days of the publication of this notice. "
        "Address appeals to the Environmental Assessment Board.")


def post(**changes):
    fields = {"id": int(ID), "link": f"https://{HOST}/download/{SLUG}/", "slug": SLUG, "status": "publish",
              "type": "wpdmpro", "wpdmcategory": [CATEGORY], "date_gmt": "2025-04-20T23:50:15"}
    return json.dumps({**fields, **changes}).encode()


class GuyanaExemptionTests(unittest.TestCase):
    def test_binds_id_permalink_category_and_publication_time(self):
        self.assertEqual(notice_date(post(), ID, SLUG), "2025-04-20")
        for change in ({"id": int(ID) - 1}, {"link": "https://example.org/"},
                       {"wpdmcategory": []}, {"status": "draft"}, {"slug": "other"},
                       {"type": "post"}, {"date_gmt": "2025-02-30T00:00:00"}):
            with self.subTest(change=change), self.assertRaises(SubmissionStatusError):
                notice_date(post(**change), ID, SLUG)
        with self.assertRaises(SubmissionStatusError):
            notice_date(b'{"status":"draft",' + post()[1:], ID, SLUG)

    def test_checks_the_notice_including_the_appeal(self):
        confirm_exemption(TEXT)
        for before, after in (("is, therefore, exempt", "is not exempt"), ("EIA not required", "EIA required"),
                              ("(30)", "(60)"), ("may lodge", "may not lodge"),
                              ("Assessment Board", "Protection Agency")):
            with self.subTest(before=before), self.assertRaises(SubmissionStatusError):
                confirm_exemption(TEXT.replace(before, after))
        with self.assertRaises(SubmissionStatusError):
            check_pdf(b"<html>Download</html>")

    def test_exact_record_and_only_safe_output(self):
        with patch("adapters.guyana_environment.fetch", side_effect=[post(), b"testPDF"]) as get, patch(
                "adapters.guyana_environment.check_pdf") as check:
            result = GuyanaExemptionNotice().status(ID + "|" + SLUG)
            self.assertEqual(result, {"state": STATE, "publication_date": "2025-04-20", "source": SOURCE, "events": []})
            self.assertEqual(get.call_args_list[1].args[0], f"/download/{SLUG}/?wpdmdl={ID}")
            check.assert_called_once_with(b"testPDF")

    def test_stops_before_download_for_a_different_notice(self):
        with patch("adapters.guyana_environment.fetch", return_value=post(slug="different")) as get:
            with self.assertRaises(SubmissionStatusError):
                GuyanaExemptionNotice().status(ID + "|" + SLUG)
            get.assert_called_once()
        with patch("adapters.guyana_environment.fetch") as get:
            for ref in ("123", ID + "|../elsewhere", ID + "|60-days-public-notice-example"):
                with self.subTest(ref=ref), self.assertRaises(ValueError):
                    GuyanaExemptionNotice().status(ref)
            get.assert_not_called()
