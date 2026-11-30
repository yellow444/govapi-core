import gzip
import hashlib
from io import BytesIO
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from adapters.seychelles_fsa import DealerSurrender, EFFECT, NOTICE, BETWEEN, PREFIX, TITLE, binding, selection, read_response
from adapters.submission_status import SubmissionStatusError


SLUG = "surrendering-of-securities-dealer-licence-of-fictional-example"
NAME = "Fictional Securities Ltd"
NUMBER = "SD999"
PERSON = "Example Representative"
REF = "|".join((SLUG, NUMBER, NAME))
PIN = REF + "|2025-01-21|2025-01-22"
HEADLINE = f"{TITLE}{NAME} ({NUMBER}) and Securities Dealer Representative Licence of {PERSON} (SDR999)"
STATEMENT = NOTICE + NAME + BETWEEN + PERSON + EFFECT + "January 21st, 2025."


def sample():
    return (f'<html><head><link rel="canonical" href="https://fsaseychelles.sc{PREFIX}{SLUG}"></head>'
            f'<body><div class="article-details" itemtype="https://schema.org/Article">'
            f'<h2 itemprop="headline">{HEADLINE}</h2>'
            f'<time itemprop="datePublished" datetime="2025-01-22T12:23:00+04:00">22 January 2025</time>'
            f'<div itemprop="articleBody"><p>{STATEMENT}</p></div></div></body></html>').encode()


@unittest.skipUnless(find_spec("bs4"), "Install beautifulsoup4 for the FSA notice fixtures.")
class DealerSurrenderTests(unittest.TestCase):
    def test_dates_and_local_binding(self):
        with patch("adapters.seychelles_fsa.get_notice", return_value=sample()) as get:
            value = DealerSurrender().status(REF)
            self.assertEqual(value["surrender_effective_on"], "2025-01-21")
            self.assertEqual(value["notice_published_on"], "2025-01-22")
            self.assertEqual(DealerSurrender().status(PIN), value)
            self.assertEqual(get.call_args.args, (SLUG,))
        with self.assertRaises(ValueError):
            binding(REF)

    def test_different_entity_action_document_or_dates(self):
        raw = sample()
        for old, new in (
                (HEADLINE, HEADLINE.replace(NUMBER, "SD998")), (STATEMENT, STATEMENT.replace(NAME, NAME + " II")),
                (STATEMENT, STATEMENT.replace(PERSON, "Other Representative")),
                ("have been surrendered", "have been suspended"), ("21st", "21th"),
                ("22 January 2025", "24 January 2025"), ("SDR999)", "SD999)"),
                (PREFIX + SLUG, "/different-article"), ('</html>', ''), ("Section 30(1)", "Section 30(2)"),
                ('<p>', '<p>Additional operative declaration.</p><p>')):
            with self.subTest(), patch("adapters.seychelles_fsa.get_notice", return_value=raw.replace(old.encode(), new.encode())):
                with self.assertRaises(SubmissionStatusError):
                    DealerSurrender().status(REF)
        with patch("adapters.seychelles_fsa.get_notice", return_value=raw), self.assertRaises(SubmissionStatusError):
            DealerSurrender().status(PIN.replace("2025-01-21", "2025-01-20"))
        with self.assertRaises(ValueError):
            selection(REF.replace(SLUG, "https://example.invalid/article"))

    def test_bounded_transport(self):
        class Response(BytesIO):
            def __init__(self, data, encoding):
                super().__init__(data)
                self.encoding = encoding

            def getheader(self, key, default):
                return self.encoding

        raw = sample()
        self.assertEqual(read_response(Response(gzip.compress(raw), "gzip")), raw)
        self.assertEqual(read_response(Response(raw, "identity")), raw)
        for data, kind in ((gzip.compress(b"a" * 600000), "gzip"), (gzip.compress(raw)[:-10], "gzip"), (raw, "other")):
            with self.subTest(), self.assertRaises(SubmissionStatusError):
                read_response(Response(data, kind))

    def test_operator_saved_notice(self):
        with TemporaryDirectory() as temporary:
            raw = sample()
            digest = hashlib.sha256(raw).hexdigest()
            path = Path(temporary) / (digest + ".html")
            path.write_bytes(raw)
            reader = DealerSurrender(temporary)
            with patch("adapters.seychelles_fsa.get_notice", side_effect=AssertionError):
                self.assertEqual(reader.status(REF + "|" + digest)["retrieval"], "operator-saved")
                self.assertEqual(binding(PIN), binding(PIN + "|" + digest))
                path.write_bytes(raw.replace(b"January", b"February"))
                with self.assertRaises(SubmissionStatusError):
                    reader.status(PIN + "|" + digest)
