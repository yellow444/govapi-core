import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from adapters.mongolia_petition import HOST, MongoliaPetition, REACHED, petition_binding
from adapters.submission_status import SubmissionStatusError
from public_case_watch import MONGOLIA_REACHED, MONGOLIA_SOURCE, status_code
from serve import BellExport


PAGE = "11111111-2222-4333-8444-555555555555"
NUMBER = "PN-209903-001"
REFERENCE = f"{PAGE}|{NUMBER}"


def panel(kind, count="900", target="800", state=REACHED):
    return f'''<div class="{kind}"><h1>{state}</h1><div class="c-progress-bar">
        <div><h4>{count}</h4><span> хүн зурсан</span></div>
        <div><h4>{target}</h4><span> гарын үсэг цуглуулах</span></div></div></div>'''


def html(mobile=None, desktop=None, number=NUMBER, page=PAGE):
    return f'''<meta property="og:url" content="https://{HOST}/Detail?id={page}"><div id="Detail">
        <div><label>Өргөдлийн дугаар:</label><span class="pet-no">{number}</span></div>
        {panel("mob-block") if mobile is None else mobile}
        {panel("mob-none") if desktop is None else desktop}</div><h1>{REACHED}</h1>'''


class PetitionTests(unittest.TestCase):
    def test_only_exact_public_milestone(self):
        with patch("adapters.mongolia_petition.read_page", return_value=html()) as get:
            self.assertEqual(MongoliaPetition().status(REFERENCE),
                             {"state": MONGOLIA_REACHED, "source": MONGOLIA_SOURCE, "events": []})
            get.assert_called_once_with("/Detail?id=" + PAGE)

    def test_foreign_page_missing_label_or_conflicting_counts(self):
        cases = [html(number=NUMBER + "1"), html(page=PAGE + "2"), html(mobile=""),
                 html(desktop=panel("mob-none", state="Other")),
                 html(mobile=panel("mob-block", count="899")), html(desktop=panel("mob-none", target="0")),
                 html(mobile=panel("mob-block", count="799"), desktop=panel("mob-none", count="799")),
                 html(mobile=panel("mob-block", count="9,00")), html()+html()]
        for value in cases:
            with self.subTest(value=value[:40]), patch("adapters.mongolia_petition.read_page", return_value=value):
                with self.assertRaises(SubmissionStatusError):
                    MongoliaPetition().status(REFERENCE)

    def test_rejects_malformed_reference_before_reading(self):
        with patch("adapters.mongolia_petition.read_page") as get:
            for reference in (PAGE, f"{PAGE}|{NUMBER}&x=y", NUMBER):
                with self.assertRaises(ValueError):
                    MongoliaPetition().status(reference)
            get.assert_not_called()

    def test_archive_rejects_same_alias_rebound_to_another_petition(self):
        alias = "my-petition"
        item = {"id": f"watch:{alias}:{status_code(MONGOLIA_REACHED)}", "subject": f"{alias} · {MONGOLIA_REACHED}",
                "received_at": "2099-05-01T01:02:03+00:00"}
        snapshot = {"schema": 1, "country": "mn", "environment": "prod", "organization": "local-office",
                    "case_binding": [alias, petition_binding(REFERENCE)], "items": [item]}
        with TemporaryDirectory() as directory:
            file = Path(directory) / "feed.json"
            file.write_text(json.dumps(snapshot), encoding="utf-8")
            archive = BellExport(file, mn_provider=(None, None, None, {alias: REFERENCE}))
            self.assertNotIn("case_binding", archive.read())
            for reference in (REFERENCE+"1", REFERENCE.replace("1111", "2222", 1)):
                with self.assertRaises(ValueError):
                    BellExport(file, mn_provider=(None, None, None, {alias: reference}))
