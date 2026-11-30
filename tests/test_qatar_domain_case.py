import unittest

from adapters.qatar_domain_case import binding, read_summary, selector
from adapters.submission_status import SubmissionStatusError


CASE = "DQA2099-0999"
DOMAIN = "example.qa"
PARTY = "Example Organization"


def summary(outcome, date=None):
    rows = [("WIPO Case Number", CASE), ("Domain name(s)", DOMAIN), ("Complainant", PARTY), ("Decision", outcome)]
    if date:
        rows.append(("Decision Date", date))
    cells = "".join(f"<tr><td><b>{label}</b></td><td>{value}</td></tr>" for label, value in rows)
    return f"<h1>Case Details for WIPO Case {CASE}</h1><h2>WIPO Case Summary</h2><table>{cells}</table>".encode()


class QatarSummary(unittest.TestCase):
    def test_selects_case_and_returns_only_confirmed_fields(self):
        order = f'<a href="/amc/en/domains/search/text.jsp?case={CASE}">Transfer</a>'
        page = summary(order, "June 10, 2099")
        self.assertEqual(read_summary(page, CASE, DOMAIN, PARTY),
                         {"state": "Transfer ordered", "decision_date": "2099-06-10"})
        self.assertEqual(read_summary(summary("Terminated"), CASE, DOMAIN, PARTY),
                         {"state": "Proceeding terminated"})
        for bad in [page.replace(DOMAIN.encode(), b"other.qa"), page.replace(b"<b>Decision Date", b"<b>Complainant"),
                    page.replace(b"?case=" + CASE.encode(), b"?case=unrelated"), summary("Transfer"),
                    summary("Terminated", "June 10, 2099"), summary("Pending"), summary(order, "June 31, 2099")]:
            with self.assertRaises(SubmissionStatusError):
                read_summary(bad, CASE, DOMAIN, PARTY)
        with self.assertRaises(SubmissionStatusError):
            read_summary(page, CASE, DOMAIN, "Different organization")

    def test_private_selector_and_binding(self):
        ref = "|".join((CASE, DOMAIN, PARTY))
        self.assertEqual(selector(ref), (CASE, DOMAIN, PARTY))
        self.assertNotEqual(binding(ref), binding(ref.replace(DOMAIN, "other.qa")))
        for invalid in [ref.replace("DQA", "D"), ref.replace(".qa", ".com"), ref + "|extra",
                        ref.replace(DOMAIN, "abc.example.qa/"), ref.replace(DOMAIN, "-abc.qa")]:
            with self.assertRaises(ValueError):
                selector(invalid)
