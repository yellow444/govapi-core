import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from adapters.submission_status import SubmissionStatusError
from adapters.timor_bank_licence import TimorBankGrant, binding, verify_grant, selector
from public_case_watch import TL_GRANT, TL_SOURCE, TL_URL
from serve import BellExport

BANK = "Example Bank, S.A."
DAY = "2024-02-29"


def notice(*, bank=BANK, body_bank=BANK):
    return f"""<main id="news-content"><main class="news-detail">
      <section class="news-head"><span class="news-badge">Press Release</span>
      <h4 class="news-title">Board of Directors of Banco Central de Timor-Leste Approves Definitive License for {bank}</h4>
      <div class="news-meta"><span><i class="bi-calendar3"></i>29 February 2024</span></div></section>
      <div class="row"><div class="col-lg-8"><div class="news-content">
      <p><strong>Dili, 29 February 2024</strong> – T<span>he Governing Board of Banco Central de Timor-Leste (BCTL)
       officially granted a Level C bank license to {body_bank}, authorizing its operation within Timor-Leste.</span></p>
      </div></div></div></main></main>"""


class TimorBankTests(TestCase):
    def test_exact_grantee_and_publication_date(self):
        article = "a" * 32
        key = "|".join((article, BANK, DAY))
        with patch("adapters.timor_bank_licence.read_article", return_value=notice()) as read:
            result = TimorBankGrant().status(key)
        read.assert_called_once_with(article)
        self.assertEqual(result["notice_published_on"], DAY)
        self.assertEqual(result["events"], [])
        self.assertNotIn(BANK, str(result))
        self.assertNotIn(article, str(result))
        self.assertNotEqual(binding(key), binding(key.replace(BANK, "Other Bank")))

    def test_mismatch_and_unrelated_mention(self):
        good = notice()
        pages = [notice(bank="Other"), notice(body_bank=BANK + " Holdings"),
                 good.replace("29 February 2024", "28 February 2024", 1), good.replace("Level C", "Level B"),
                 good.replace("officially granted", "proposed to grant"), good.replace("Press Release", "Opinion"),
                 good.replace("Dili, 29 February", "Dili, 28 February"),
                 good.replace("</p>", "</p><p>also officially granted a Level C bank license to Other</p>"),
                 notice(body_bank="Other") + "<aside>" + good.split("<p>")[1].split("</p>")[0] + "</aside>",
                 good + good]
        for page in pages:
            with self.subTest(), self.assertRaises(SubmissionStatusError):
                verify_grant(page, BANK, DAY)

    def test_selector_is_an_article_key_on_the_fixed_authority(self):
        part = f"|{BANK}|{DAY}"
        for bad in ("https://example.invalid/" + "f" * 32 + part, "f" * 31 + part, "f" * 32 + part + "|more",
                    "f" * 32 + part.replace(DAY, "2024-02-30"), "f" * 32 + part.replace(BANK, "  Other")):
            with self.subTest(), self.assertRaises(ValueError):
                selector(bad)

    def test_restarted_core_reads_only_the_selected_grant(self):
        reference = "|".join(("a" * 32, BANK, DAY))
        provider = (TimorBankGrant(), None, "", {"my-record": reference})
        item = {"id": f"bctl-grant:my-record:{DAY}", "subject": f"my-record · {TL_GRANT}",
                "received_at": "2024-03-01T10:00:00+00:00"}
        feed = {"schema": 1, "country": "tl", "organization": "office", "environment": "prod",
                "source": TL_SOURCE, "source_url": TL_URL, "case_binding": ["my-record", binding(reference)]}
        with TemporaryDirectory() as directory:
            path = Path(directory) / "feed.json"
            path.write_text(json.dumps({**feed, "items": [item]}), encoding="utf-8")
            self.assertEqual(BellExport(path, tl_provider=provider).read()["items"], [item])
            for change in ({"subject": "Licence renewed"}, {"id": "bctl-grant:my-record:2024-03-01"}):
                path.write_text(json.dumps({**feed, "items": [{**item, **change}]}), encoding="utf-8")
                with self.assertRaises(ValueError):
                    BellExport(path, tl_provider=provider)
