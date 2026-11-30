import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from adapters.grenada_broker_notice import BrokerRegistrationNotice, binding, selector, verify_notice
from adapters.submission_status import SubmissionStatusError
from public_case_watch import GD_STATES, gd_observation
from serve import BellExport

NAME = "Example Broker Ltd."
SLUG = "02-02-2096-notice-cancellation-of-registration-example"
EVENT = "2096-01-19"
NOTICE = "2096-02-03"


def reference(basis="expired", name=NAME):
    return "|".join((SLUG, name, basis, EVENT, NOTICE))


def text(basis, name=NAME):
    start = ("The registration certificate held by " + name + " (insurance broker) expired on January 19, 2096, "
             "and has not been renewed. Therefore, the entity is not authorised to conduct insurance business"
             if basis == "expired" else name + " has requested that its registration be cancelled with effect from January 19, 2096. "
             "Therefore, the Broker is no longer authorised to conduct insurance business.")
    return ("NOTICE\nCANCELLATION OF REGISTRATION\n" + start + "\nThe general public, including clients, should take note.\n"
            "Example Official\nExecutive Director\nGrenada Authority for the Regulations\nof Financial Institutions (GARFIN)\nFebruary 3, 2096")


class GrenadaBrokerTests(TestCase):
    def test_exact_broker_and_signed_dates_for_each_disposition(self):
        for basis in GD_STATES:
            verify_notice(text(basis), NAME, basis, EVENT, NOTICE)
            self.assertEqual(selector(reference(basis))[-3:], (basis, EVENT, NOTICE))
        self.assertNotEqual(binding(reference()), binding(reference(name="Another Broker")))
        for value in (reference().replace(SLUG, "../download"), reference().replace(EVENT, "2096-02-04"),
                      reference().replace(NOTICE, "2096-02-30"), reference().replace("expired", "suspended")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                selector(value)

    def test_rejects_mismatched_reason_entity_notice_and_chronology(self):
        for body, broker, basis, event, notice in [
            (text("cancelled"), NAME, "expired", EVENT, NOTICE), (text("expired"), "Example", "expired", EVENT, NOTICE),
            (text("expired"), NAME, "expired", "2096-01-18", NOTICE), (text("expired"), NAME, "expired", EVENT, "2096-02-02"),
            (text("expired").replace("not authorised", "authorised"), NAME, "expired", EVENT, NOTICE),
            (text("expired").replace("Executive Director", "Account manager"), NAME, "expired", EVENT, NOTICE),
            (text("expired").replace("CANCELLATION", "APPLICATION"), NAME, "expired", EVENT, NOTICE),
            (text("cancelled").replace("the Broker is no longer", "the Broker is still"), NAME, "cancelled", EVENT, NOTICE)]:
            with self.subTest(broker=broker, basis=basis, notice=notice), self.assertRaises(SubmissionStatusError):
                verify_notice(body, broker, basis, event, notice)

    def test_requires_an_original_pdf(self):
        with patch("adapters.grenada_broker_notice.download_decision_pdf", return_value=b"not a decision"):
            with self.assertRaises(SubmissionStatusError):
                BrokerRegistrationNotice().status(reference())

    def test_reopened_archive_matches_selection_without_refetching(self):
        alias = "my-broker"
        pair = [alias, binding(reference())]
        value = ".".join(("expired", EVENT, NOTICE))
        item = {"id": f"garfin-broker:{alias}:{value}", "subject": alias + " · " + GD_STATES["expired"],
                "received_at":"2096-02-05T12:15:00+00:00"}
        feed = {"schema":1,"country":"gd","organization":"my-office","environment":"prod",
                "case_binding":pair,"items":[item]}
        with TemporaryDirectory() as d:
            path = Path(d)/"gd.json"
            path.write_text(json.dumps(feed))
            provider = (None, None, None, {alias:reference()})
            archive = BellExport(path, gd_provider=provider)
            self.assertEqual(archive.read()["items"], [item])
            for bad in ({**feed,"environment":"test"}, {**feed,"case_binding":[alias, "a"*64]},
                        {**feed,"items":[{**item,"id":item["id"].replace(EVENT,"2096-01-18")}]},
                        {**feed,"items":[{**item,"id":item["id"].replace("expired","cancelled"),
                                          "subject":alias+" · "+GD_STATES["cancelled"]}]}):
                path.write_text(json.dumps(bad))
                with self.subTest(), self.assertRaises(ValueError):
                    BellExport(path, gd_provider=provider)
