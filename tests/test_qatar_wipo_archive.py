import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock

from public_case_watch import QA_SOURCE, QA_URL
from serve import BellExport, Handler


class QatarWipoArchive(TestCase):
    def feed(self, value="transfer.2025-02-01", label="Transfer ordered"):
        return {"schema": 1, "country": "qa", "organization": "one-office", "environment": "prod",
                "source": QA_SOURCE, "source_url": QA_URL, "case_binding": ["my-domain", "a" * 64],
                "items": [{"id": f"wipo-qa:my-domain:{value}", "subject": f"my-domain · {label}",
                           "received_at": "2025-02-02T03:04:05+00:00"}]}

    def archive(self, path, feed, digest="a" * 64):
        path.write_text(json.dumps(feed), encoding="utf-8")
        provider = Mock()
        provider.binding.return_value = digest
        return BellExport(path, qa_provider=(provider, None, None, {"my-domain": "local-only"}))

    def test_reads_dated_and_undated_terminal_observations(self):
        with TemporaryDirectory() as d:
            path = Path(d) / "feed.json"
            for value, label, date in (("transfer.2025-02-01", "Transfer ordered", "2025-02-01"),
                                       ("terminated", "Proceeding terminated", None)):
                archive = self.archive(path, self.feed(value, label))
                handler = Mock()
                handler.server.mdex_exports = {}
                handler.server.bell_exports = {"qa": archive}
                Handler.bell_archive_response(handler, {"country": ["qa"], "reference": ["my-domain"]})
                status, output = handler.json_response.call_args.args
                self.assertEqual(status, 200)
                row, = output["notifications"]
                self.assertEqual((row["status"], row.get("decision_date")), (label, date))
                self.assertIn("observed_at", row)
                self.assertNotIn("case_binding", output)

    def test_rejects_bad_attribution_binding_date_and_cardinality(self):
        with TemporaryDirectory() as d:
            path = Path(d) / "feed.json"
            for feed, digest in (
                (self.feed(), "b" * 64),
                ({**self.feed(), "source": "Different publisher"}, "a" * 64),
                ({**self.feed(), "items": []}, "a" * 64),
                (self.feed("terminated.2025-02-01", "Proceeding terminated"), "a" * 64),
                (self.feed("transfer.2025-02-01", "Proceeding terminated"), "a" * 64),
            ):
                with self.assertRaises(ValueError):
                    self.archive(path, feed, digest).read()
