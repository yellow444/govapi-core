from importlib.util import find_spec
import json
from inspect import signature
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import Mock

from adapters.lebanon_procurement import binding, printed_date, published_history
from public_case_watch import public_attribution
from serve import BellExport


def table(data):
    return "<table>" + "".join(f"<tr><th>{k}</th><td>{v}</td></tr>" for k, v in data.items()) + "</table>"


def page(lots=("1",), winner="Example Supplier", contract_lot=None):
    announcement = table({"Purchase code": "Example purchase"})
    award = table({"Award publish date": "Monday 1 June 2026", "Result": "awarded", "Awarded supplier": winner})
    signature = table({"Supplier": winner, "Date Signed": "Thursday 18 June 2026"})
    if contract_lot:
        signature = f"<fieldset><legend>المجموعة ({contract_lot}) -</legend>{signature}</fieldset>"
    headings = "".join(f'<h2 class="accordion-header">المجموعة ({lot}) -</h2>' for lot in lots)
    awards = "".join(f"<fieldset><legend>المجموعة ({lot}) -</legend>{award}</fieldset>" for lot in lots)
    return (f'<div id="tenderInfo">{announcement}{headings}</div><div id="tenderdeadline">{awards}</div>'
            f'<div id="offerGuarentee">{signature}</div>')


@skipUnless(find_spec("bs4"), "Install beautifulsoup4 to run the PPA archive fixtures.")
class LebanonProcurementTests(TestCase):
    def test_bell_export_preserves_positional_provider_order(self):
        parameters = list(signature(BellExport).parameters)
        self.assertEqual(parameters[parameters.index("anaf_pilot") + 1], "ki_provider")
        self.assertEqual(parameters[-17:], ["wipo_providers", "sl_provider", "lb_provider", "ni_provider", "gw_provider", "mz_provider", "be_provider", "hk_provider", "jm_provider", "sm_provider", "ba_provider", "sg_provider", "bn_provider", "dj_provider", "ss_provider", "cm_provider", "lu_provider"])

    def test_published_award_and_date_signed(self):
        history = published_history(page(), "Example purchase", "1", "Example Supplier")
        self.assertEqual(history, [{"status": "Lot award published", "date": "2026-06-01"},
                                   {"status": "Contract signed", "date": "2026-06-18"}])

    def test_unlabeled_signature_cannot_cross_lots(self):
        for selected in ("1", "2"):
            result = published_history(page(("1", "2")), "Example purchase", selected, "Example Supplier")
            self.assertEqual(len(result), 1)
        multi = page(("1", "2"), contract_lot="2")
        self.assertEqual(len(published_history(multi, "Example purchase", "1", "Example Supplier")), 1)
        self.assertEqual(len(published_history(multi, "Example purchase", "2", "Example Supplier")), 2)

    def test_mismatch_and_duplicate_rejected(self):
        for purchase, lot, name in (("other", "1", "Example Supplier"), ("Example purchase", "2", "Example Supplier"),
                                    ("Example purchase", "1", "Other Supplier")):
            with self.assertRaises(ValueError):
                published_history(page(), purchase, lot, name)
        with self.assertRaises(ValueError):
            published_history(page(("1", "1")), "Example purchase", "1", "Example Supplier")
        with self.assertRaises(ValueError):
            printed_date("Friday 18 June 2026")

    def test_refresh_keeps_identity_and_lot_switch_changes_it(self):
        identity = "|123|Example purchase|1|Example Supplier"
        self.assertEqual(binding("a" * 64 + identity), binding("b" * 64 + identity))
        self.assertNotEqual(binding("a" * 64 + identity), binding("a" * 64 + identity.replace("|1|", "|2|")))

    def test_bell_import_checks_stages_against_original(self):
        reference = "a" * 64 + "|123|Example purchase|1|Example Supplier"
        alias = "my-lot"
        history = published_history(page(), "Example purchase", "1", "Example Supplier")
        reader = Mock()
        reader.status.return_value = {"published_history": history}
        provider = (reader, ValueError, "Lebanon PPA procurement lot", {alias: reference})
        items = [{"id": f"lb-ppa:{alias}:{stage}.{record['date']}", "subject": f"{alias} · {record['status']}",
                  "received_at": "2026-07-01T10:00:00+00:00"} for stage, record in zip(("award", "signed"), history)]
        feed = {"country": "lb", "schema": 1, "environment": "prod", "organization": "one-office",
                "case_binding": [alias, binding(reference)], "items": items, **public_attribution("lb", "prod")}
        with TemporaryDirectory() as directory:
            path = Path(directory) / "feed.json"
            path.write_text(json.dumps(feed), encoding="utf-8")
            self.assertEqual(len(BellExport(path, lb_provider=provider).read()["items"]), 2)
            for wrong in ([items[1]], [items[0], {**items[1], "id": f"lb-ppa:{alias}:signed.2026-06-19"}]):
                path.write_text(json.dumps({**feed, "items": wrong}), encoding="utf-8")
                with self.assertRaises(ValueError):
                    BellExport(path, lb_provider=provider)
