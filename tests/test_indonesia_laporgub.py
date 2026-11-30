"""Test provincial detail-page binding using invented complaint codes."""

from email.message import Message
from importlib.util import find_spec
import unittest
from unittest.mock import MagicMock, patch

from adapters.indonesia_laporgub import CentralJavaComplaint, LIMIT, fetch, read_case
from adapters.submission_status import SubmissionStatusError


CODE = "LGZZ" + "0" * 8
OTHER = "LGZZ" + "1" * 8


def header(code=CODE, state="Verifikasi", visibility="Public"):
    return (f"<div><div><h2>Rincian Aduan</h2><p>{code}</p></div>"
            f'<div><span class="status-badge">{state}</span>'
            f'<span class="jenis-badge">{visibility}</span></div></div>')


def page(card, title=CODE, timeline="Selesai"):
    return (f"<html><head><title>LaporGub! - Detail Aduan {title}</title></head>"
            f'<body><main id="main-content"><h1>Detail Aduan</h1><article>{card}'
            f"<h4>{timeline}</h4><p>A fictional description by a private author</p></article>"
            "</main></body></html>")


@unittest.skipUnless(find_spec("bs4"), "Install the Central Java parser for these fixtures.")
class CentralJavaCaseTest(unittest.TestCase):
    def test_current_public_badge_and_local_projection(self):
        for state, old in (("Verifikasi", "Selesai"), ("Selesai", "Verifikasi")):
            result = read_case(page(header(state=state), timeline=old), CODE)
            self.assertEqual(result, {"state": state, "source": "Central Java Provincial Government · LaporGub",
                                      "events": []})

    def test_require_the_same_public_case_and_supported_current_state(self):
        for body in [page(header(), title=OTHER), page(header(code=OTHER)), page(header(visibility="Private")),
                     page(header(state="Another state")), page(header()+header()), page(header()).replace(
                         '<span class="jenis-badge">Public</span>', '')+'<span class="jenis-badge">Public</span>',
                     page(header().replace('class="status-badge"', 'class="timeline-badge"')),
                     page(header()+ '<article>'+header(code=OTHER)+'</article>'),
                     page(header().replace('class="jenis-badge">Public', 'class="jenis-badge">Private') +
                          '<span class="jenis-badge">Public</span>')]:
            with self.subTest(body=body), self.assertRaises(SubmissionStatusError):
                read_case(body, CODE)

    def test_never_query_partial_codes_or_urls(self):
        with patch("adapters.indonesia_laporgub.fetch") as getter:
            for value in [CODE[:-1], f"https://example.org/{CODE}", CODE+"?view=public"]:
                with self.assertRaises(ValueError):
                    CentralJavaComplaint().status(value)
            getter.assert_not_called()


class ProvincialTransportTest(unittest.TestCase):
    def test_refuses_redirects_large_results_and_non_html(self):
        for status, mime, raw in [(302, "text/html", b""), (200, "application/json", b"{}"),
                                  (200, "text/html", b"x" * (LIMIT + 1))]:
            headers = Message()
            headers['Content-Type'] = mime
            conn = MagicMock()
            response = conn.getresponse.return_value.__enter__.return_value
            response.status, response.headers, response.read.return_value = status, headers, raw
            with patch("adapters.indonesia_laporgub.HTTPSConnection", return_value=conn), self.assertRaises(SubmissionStatusError):
                fetch(CODE)
            self.assertEqual(conn.request.call_count, 1)
            self.assertEqual(conn.request.call_args.args, ("GET", f"/detail/{CODE}.html"))
