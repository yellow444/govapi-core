import unittest

from adapters.submission_status import SubmissionStatusError
from adapters.wipo_domain_case import WipoDomainCase, read_summary, selector
from public_case_watch import WIPO_CASES, WIPO_LABELS


class NationalDomainCases(unittest.TestCase):
    def test_jurisdiction_case_party_and_remedy_must_agree(self):
        labels = {"transfer": "Transfer", "denied": "Complaint denied", "terminated": "Terminated"}
        for country, (_, outcomes) in WIPO_CASES.items():
            case = f"D{country.upper()}2099-0100"
            domain = f"example.{country}"
            party = "Example Organization"
            reference = "|".join((case, domain, party))
            self.assertEqual(selector(reference, country), (case, domain, party))
            self.assertEqual(len(WipoDomainCase(country).binding(reference)), 64)
            for other in WIPO_CASES.keys() - {country}:
                with self.assertRaises(ValueError):
                    selector(reference, other)
            for code, label in labels.items():
                with self.subTest(country=country, outcome=code):
                    rows = {"WIPO Case Number": case, "Domain name(s)": domain, "Complainant": party, "Decision": label}
                    if code != "terminated":
                        rows["Decision"] = f'<a href="/amc/en/domains/search/text.jsp?case={case}">{label}</a>'
                        rows["Decision Date"] = "April 10, 2099"
                    table = "".join(f"<tr><td>{k}</td><td>{v}</td></tr>" for k, v in rows.items())
                    raw = f"<h1>Case Details for WIPO Case {case}</h1><h2>WIPO Case Summary</h2><table>{table}</table>".encode()
                    if code not in outcomes:
                        with self.assertRaises(SubmissionStatusError):
                            read_summary(raw, case, domain, party, country)
                        continue
                    saved = read_summary(raw, case, domain, party, country)
                    self.assertEqual(saved["state"], WIPO_LABELS[code])
                    self.assertEqual(saved.get("decision_date"), None if code == "terminated" else "2099-04-10")
                    with self.assertRaises(SubmissionStatusError):
                        read_summary(raw, case, domain, "Different organization", country)
