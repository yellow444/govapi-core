from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from adapters.bangladesh_award import BangladeshAward, award_binding, read_card
from adapters.provider_status import bind_provider
from adapters.submission_status import SubmissionStatusError
from public_case_watch import BANGLADESH_AWARD, BANGLADESH_SOURCE, BANGLADESH_URL
from serve import BellExport


IDENTITY = ["1", "Demo reference", "Demo package", "Example supplier"]
REFERENCE = "bppa:" + "|".join(IDENTITY)
FIELDS = {
    "Invitation/Proposal Reference No": IDENTITY[1], "Tender/Proposal Package No": IDENTITY[2],
    "Name of Supplier/Contractor/Consultant": IDENTITY[3], "Is the Contract Signed with the same person stated in the NOA": "Yes",
    "Date of Notification of Award": "02/01/2026", "Date of Contract Signing": "04/01/2026",
}


def detail(fields):
    rows = "".join(f"<tr><th>{key}</th><th>:</th><td>{value}</td></tr>" for key, value in fields)
    return (f'<html><a href="http://bangla.bppa.gov.bd/contract-award-details/contract-awards-1.html">Bangla</a>'
            f'<div id="bodyContent"><div class="panel-body table-responsive"><h5>Invitation for Contract Awards Detail</h5>'
            f"<h4>GOVERNMENT OF THE PEOPLE'S REPUBLIC OF BANGLADESH</h4><table class=table-condensed>"
            f"<tr><td><h3>INFORMATION ON AWARD</h3></td></tr>{rows}</table></div></div></html>").encode()


class BangladeshAwardTests(unittest.TestCase):
    def test_official_identity_and_calendar_fields(self):
        raw = detail(FIELDS.items())
        result = read_card(raw, IDENTITY)
        self.assertEqual((result["notification_date"], result["contract_signing_date"]), ("2026-01-02", "2026-01-04"))
        for index in range(4):
            different = IDENTITY.copy()
            different[index] += "x"
            with self.assertRaises(SubmissionStatusError):
                read_card(raw, different)
        for change in ({"Is the Contract Signed with the same person stated in the NOA": "No"},
                       {"Date of Notification of Award": "31/02/2026"}, {"Date of Contract Signing": "01/01/2026"}):
            with self.assertRaises(SubmissionStatusError):
                read_card(detail((FIELDS | change).items()), IDENTITY)
        with self.assertRaises(SubmissionStatusError):
            read_card(detail([*FIELDS.items(), ("Tender/Proposal Package No", IDENTITY[2])]), IDENTITY)

    def test_retained_original_and_restarted_archive(self):
        with TemporaryDirectory() as temp:
            p = Path(temp)
            original = detail(FIELDS.items())
            digest = sha256(original).hexdigest()
            ref = REFERENCE + "|" + digest
            reader = BangladeshAward(p)
            html = p / (digest + ".html")
            html.write_bytes(original)
            self.assertEqual(reader.status(ref)["retrieval"], "retained")
            self.assertEqual(award_binding(ref), award_binding(REFERENCE))
            archive = p / "award.json"
            archive.write_text(json.dumps({
                "schema": 1, "country": "bd", "environment": "prod", "organization": "office",
                "source": BANGLADESH_SOURCE, "source_url": BANGLADESH_URL, "case_binding": ["my-award", award_binding(ref)],
                "items": [{"id": "bppa:my-award:2026-01-02.2026-01-04", "subject": "my-award · " + BANGLADESH_AWARD,
                           "received_at": "2026-01-05T00:00:00+00:00"}],
            }), encoding="utf-8")
            references = {"my-award": ref}
            provider = (reader, SubmissionStatusError, "BPPA supplier contract award", references)
            self.assertEqual(BellExport(archive, bd_provider=provider).country, "bd")
            for old in IDENTITY[1:]:
                references["my-award"] = ref.replace(old, "Different selection")
                with self.assertRaisesRegex(ValueError, "different provider record"):
                    BellExport(archive, bd_provider=provider)
            html.write_bytes(original + b" ")
            with self.assertRaises(SubmissionStatusError):
                reader.status(ref)

    def test_preserve_dak_and_allow_public_only_without_token(self):
        original = detail(FIELDS.items())
        with patch.dict("os.environ", {}, clear=True), patch("adapters.bangladesh_award.fetch", return_value=original):
            public, _, _ = bind_provider("bd", {"one": REFERENCE})
            self.assertEqual(public.status(REFERENCE)["retrieval"], "live")
        with patch.dict("os.environ", {"GOVAPI_BD_STATUS_TOKEN": "example-token"}), patch(
                "adapters.nothi_tracking.NothiTraining.status", return_value={"state": "new", "events": []}) as status:
            office, _, kind = bind_provider("bd", {"office": "123"})
            self.assertEqual(kind, "DAK movement")
            self.assertEqual(office.status("123")["state"], "new")
            mixed, _, _ = bind_provider("bd", {"one": REFERENCE, "office": "123"})
            self.assertEqual(mixed.status("123")["kind"], kind)
            self.assertEqual(status.call_count, 2)
