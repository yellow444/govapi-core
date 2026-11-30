from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from adapters.bahrain_opening import BahrainOpening, SubmissionStatusError, outcome
from public_case_watch import BAHRAIN_OPENED, BAHRAIN_SOURCE, BAHRAIN_URL, status_code
from serve import BellExport


CASE = {"tender_reference": "FICTION (EXAMPLE)", "supplier": "Example Office", "offer": "Main"}
HEAD = "<title>Tender Opening Report</title><form name=OpeningStatusFrm><h2>Tender Opening Report</h2>"
REF = "<h2>Tender (PA Ref.) No : FICTION (EXAMPLE)</h2>"
COLS = "<table><tr><th>S.No.</th><th>Supplier Name</th><th>Offer Type</th><th>Total Quoted Value</th><th>Status</th></tr>"


def row(offer, state, supplier="Example Office"):
    return f"<tr><td>1-[1]</td><td>{supplier}</td><td>{offer}</td><td>0</td><td>{state}</td></tr>"


def document(rows):
    return (HEAD + REF + COLS + rows + "</table></form>").encode()


class BahrainTests(unittest.TestCase):
    def test_match_exact_supplier_and_offer_in_one_tender(self):
        raw = document(row("Main", "Financial Bid Opened") + row("Alternate1", "Other") +
                       row("Main", "Other", "Different Office"))
        self.assertEqual(outcome(raw, CASE), "Financial Bid Opened")
        for change in ({"offer": "Alternate1"}, {"offer": "Alternate2"}, {"supplier": "Different Office"},
                       {"supplier": "Example"}, {"tender_reference": "FICTION"}):
            with self.subTest(change=change), self.assertRaises(SubmissionStatusError):
                outcome(raw, {**CASE, **change})

    def test_refuse_duplicate_and_unrecognized_report(self):
        line = row("Main", "Financial Bid Opened")
        raw = document(line)
        for value in (document(line * 2), raw.replace(b"Tender Opening Report", b"Awarded Tenders"),
                      raw.replace(b"Supplier Name", b"Buyer"), raw.replace(b"1-[1]", b"Total"),
                      raw.replace(b"<td>Example Office", b"<td rowspan=2>Example Office")):
            with self.subTest(), self.assertRaises(SubmissionStatusError):
                outcome(value, CASE)

    def test_report_digest_and_offer_binding(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)
            reader = BahrainOpening(path)
            raw = document(row("Main", "Financial Bid Opened") + row("Alternate1", "Financial Bid Opened"))
            digest = sha256(raw).hexdigest()
            (path / "sample.sha256").write_text(digest)
            (path / "sample.json").write_text(json.dumps(CASE))
            doc = path / (digest + ".html")
            doc.write_bytes(raw)
            main = reader.status("sample")
            (path / "sample.json").write_text(json.dumps({**CASE, "offer": "Alternate1"}))
            self.assertNotEqual(main["offer_binding"], reader.status("sample")["offer_binding"])
            doc.write_bytes(raw + b" ")
            with self.assertRaises(SubmissionStatusError):
                reader.status("sample")
            with self.assertRaises(ValueError):
                reader.status("../outside")

    def test_restarted_export_rejects_another_supplier_tender_or_offer(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)
            case_file = path / "slot.json"
            case_file.write_text(json.dumps(CASE))
            reader = BahrainOpening(path)
            provider = (reader, SubmissionStatusError, "Retained supplier bid opening report", {"my-offer": "slot"})
            alias = "my-offer"
            code = status_code(BAHRAIN_OPENED)
            archive = path / "feed.json"
            archive.write_text(json.dumps({
                "schema": 1, "country": "bh", "organization": "example-office", "environment": "prod",
                "source": BAHRAIN_SOURCE, "source_url": BAHRAIN_URL, "case_binding": [alias, reader.reference_binding("slot")],
                "items": [{"id": f"watch:{alias}:{code}", "subject": f"{alias} · {BAHRAIN_OPENED}",
                           "received_at": "2026-01-02T01:02:03+00:00"}],
            }), encoding="utf-8")
            self.assertEqual(BellExport(archive, bh_provider=provider).country, "bh")
            for change in ({"supplier": "Different supplier"}, {"tender_reference": "Different tender"}, {"offer": "Alternate1"}):
                case_file.write_text(json.dumps({**CASE, **change}))
                with self.subTest(change=change), self.assertRaisesRegex(ValueError, "different provider record"):
                    BellExport(archive, bh_provider=provider)
