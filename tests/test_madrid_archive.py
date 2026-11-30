import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock

from adapters.madrid_archive import MadridArchive, SOURCE_URL
from serve import Handler


ROW = {"key": "1" * 64, "code": "GP18N", "recorded_on": "2026-03-01", "published_on": "2026-03-05",
       "extract_date": "2026-03-06", "observed_at": "2026-03-08T12:00:00+00:00"}
SCOPE = {"schema": 1, "service": "madrid", "country": "ch", "environment": "prod", "organization": "one-office",
         "case_binding": ["my-mark", "a" * 64]}


class MadridArchiveTests(TestCase):
    def archive(self, path, feed, digest="a" * 64):
        path.write_text(json.dumps(feed), encoding="utf-8")
        provider = Mock()
        provider.aliases.return_value = ["my-mark"]
        provider.archive_binding.return_value = digest
        return MadridArchive(path, provider)

    def test_returns_date_types_and_hides_internal_keys(self):
        newest = {**ROW, "key": "2" * 64, "code": "RFNP", "notified_on": "2026-03-02",
                  "observed_at": "2026-03-09T12:00:00Z"}
        with TemporaryDirectory() as directory:
            archive = self.archive(Path(directory) / "feed.json", {**SCOPE, "items": [ROW, newest]})
            handler = Mock()
            handler.server.madrid_archives = {("ch", "my-mark"): archive}
            Handler.bell_archive_response(handler, {"country": ["ch"], "reference": ["my-mark"],
                                                    "source": ["madrid"], "limit": ["1"]})
            status, response = handler.json_response.call_args.args
            self.assertEqual(status, 200)
            self.assertEqual(response["source_url"], SOURCE_URL)
            result, = response["notifications"]
            self.assertEqual(result["status"], "Partial refusal of protection")
            self.assertEqual(result["notified_on"], "2026-03-02")
            self.assertEqual(result["extract_date"], "2026-03-06")
            self.assertNotIn("key", result)
            self.assertNotIn("case_binding", response)

    def test_rejects_mismatched_binding_duplicate_future_and_extra_fields(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "feed.json"
            for items, digest in (
                ([ROW], "b" * 64),
                ([ROW, ROW], "a" * 64),
                ([{**ROW, "code": "UNKNOWN"}], "a" * 64),
                ([{**ROW, "published_on": "2026-04-20"}], "a" * 64),
                ([{**ROW, "unrecognized": "value"}], "a" * 64),
            ):
                with self.assertRaises(ValueError):
                    self.archive(path, {**SCOPE, "items": items}, digest)
