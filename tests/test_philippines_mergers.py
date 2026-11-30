import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from adapters.philippines_mergers import HOST, LIMIT, SNAPSHOT_SOURCE, PhilippinesMergerDecision, merger_decision
from adapters.submission_status import SubmissionStatusError


CASE = "M-2098-" + "0" * 3
TITLE = f"[PCC Case No. {CASE}] Commission Decision No. 0-M-2099 dated 02 March 2099"
LINK = f"https://{HOST}/storage/pdf-resources/example.pdf"


def row(title=TITLE, category="Commission Decisions", href=LINK):
    return f'<tr><td>{title}</td><td>{category}</td><td><a href="{href}">View</a></td></tr>'


def page(rows, extra=""):
    return ("<html><table><thead><tr><th>Name</th><th>Category</th><th>View</th></tr></thead>"
            f"<tbody>{rows}</tbody></table>{extra}</html>").encode("utf-8")


class PhilippinesMergerTests(unittest.TestCase):
    def test_redacted_decision_on_the_named_case(self):
        results = page(row(TITLE.replace("Commission Decision", "<span>Commission Decision</span>")))
        self.assertEqual(merger_decision(results, CASE), {
            "state": "Commission decision published", "decision_date": "2099-03-02", "events": []})

    def test_refuses_related_names_missing_rows_or_ambiguous_decisions(self):
        for rows in ("", row(TITLE.replace(CASE, CASE + "1")), row() * 2,
                     row() + row(f"[PCC Case No. {CASE}] Order"), row(category="Press Releases"),
                     row(href="https://example.org/view.pdf")):
            with self.subTest(rows=rows), self.assertRaises(SubmissionStatusError):
                merger_decision(page(rows), CASE)

    def test_refuses_enforcement_orders_and_invalid_or_ambiguous_dates(self):
        for before, after in (("-M-2099", "-E-2099"), ("dated", "posted"), ("March", "Mar"),
                              ("02 March", "31 February"), ("-M-2099", "-M-2098")):
            with self.subTest(after=after), self.assertRaises(SubmissionStatusError):
                merger_decision(page(row(TITLE.replace(before, after))), CASE)

    def test_refuses_incomplete_or_paginated_search_and_oversized_page(self):
        for raw in (page(row()).removesuffix(b"</html>"), page(row(), '<a rel="next">More</a>'),
                    b"x" * (LIMIT + 1)):
            with self.subTest(size=len(raw)), self.assertRaises(SubmissionStatusError):
                merger_decision(raw, CASE)

    def test_bad_mapping_never_opens_a_connection(self):
        with patch("adapters.philippines_mergers.HTTPSConnection") as connection:
            for ref in (CASE, "merger:E-2099-000", "merger:" + CASE + "/extra"):
                with self.subTest(ref=ref), self.assertRaises(ValueError):
                    PhilippinesMergerDecision().status(ref)
            connection.assert_not_called()

    def test_reads_the_completed_document_without_waiting_for_connection_close(self):
        body = page(row())
        with patch("adapters.philippines_mergers.HTTPSConnection") as opened:
            connection = opened.return_value
            response = connection.getresponse.return_value.__enter__.return_value
            response.status = 200
            response.headers.get_content_type.return_value = "text/html"
            response.read1.side_effect = [body[:-4], body[-4:], AssertionError("read past HTML")]
            result = PhilippinesMergerDecision().status("merger:" + CASE)
            self.assertEqual(result["decision_date"], "2099-03-02")
            self.assertEqual(response.read1.call_count, 2)
            self.assertIn("keyword=" + CASE, connection.request.call_args.args[1])

    def test_retries_temporary_network_failure_within_total_budget(self):
        with patch("adapters.philippines_mergers.monotonic", return_value=100), patch(
                "adapters.philippines_mergers.fetch_decisions", side_effect=[TimeoutError, page(row())]) as fetch:
            self.assertEqual(PhilippinesMergerDecision().status("merger:" + CASE)["decision_date"], "2099-03-02")
            self.assertEqual([c.args for c in fetch.call_args_list], [(CASE, 105), (CASE, 111)])

    def test_access_denied_and_rate_limit_are_not_retried(self):
        for status in (403, 429):
            with self.subTest(status=status), patch("adapters.philippines_mergers.HTTPSConnection") as opened:
                opened.return_value.getresponse.return_value.__enter__.return_value.status = status
                with self.assertRaises(SubmissionStatusError):
                    PhilippinesMergerDecision().status("merger:" + CASE)
                opened.assert_called_once()

    def test_explicit_snapshot_preserves_declared_date_and_never_contacts_provider(self):
        captured = "2024-03-04"
        case = CASE.replace("2098", "2023")
        decision = TITLE.replace(CASE, case).replace("2099", "2024")
        with TemporaryDirectory() as tmp, patch.dict("os.environ", {"GOVAPI_PH_PCC_SNAPSHOT_DIR": tmp}), patch(
                "adapters.philippines_mergers.HTTPSConnection") as opened:
            folder = Path(tmp) / captured
            folder.mkdir()
            (folder / (case + ".html")).write_bytes(page(row(decision)))
            ref = "merger:" + case + "|snapshot:" + captured
            result = PhilippinesMergerDecision().status(ref)
            self.assertEqual((result["source"], result["retrieved_on"], result["decision_date"]),
                             (SNAPSHOT_SOURCE, captured, "2024-03-02"))
            (folder / (case + ".html")).write_bytes(page(row(decision.replace("02 March", "05 March"))))
            with self.assertRaises(SubmissionStatusError):
                PhilippinesMergerDecision().status(ref)
            with self.assertRaises(SubmissionStatusError):
                PhilippinesMergerDecision().status(ref.replace("2024-03-04", "2024-03-01"))
            opened.assert_not_called()
