import unittest

from adapters.brussels_permits import HOST, BrusselsPlanningPermit, parse_permit
from adapters.submission_status import SubmissionStatusError


class BrusselsPermitTest(unittest.TestCase):
    def setUp(self):
        self.reference = "00/PU/" + "0" * 7

    def page(self, state="Octroyé", stamp="13-11-2026", ref=None):
        ref = ref or self.reference
        return (f'<link rel="canonical" href="http://{HOST}/fr/_{ref}">'
                f'<button title="Statut de la demande: {state.lower()}">{state}</button>'
                f'<table><tr><th>Référence régionale</th><td>{ref}</td></tr>'
                f'<tr><th>Décision (notification)</th><td><a>{stamp}</a><br></td></tr>'
                f'<tr><th>Adresse</th><td>Private fixture text</td></tr></table>').encode()

    def test_reads_only_the_status_and_day_of_notification(self):
        self.assertEqual(parse_permit(self.page(), self.reference),
                         {"state": "Octroyé", "events": [], "notification_date": "2026-11-13"})
        self.assertEqual(parse_permit(self.page("Instruction", ""), self.reference), {"state": "Instruction", "events": []})
        self.assertEqual(parse_permit(self.page("Refusé"), self.reference)["state"], "Refusé")
        self.assertEqual(parse_permit(self.page("Recours", "15-10-2026"), self.reference),
                         {"state": "Recours", "events": [], "notification_date": "2026-10-15"})

    def test_rejects_mismatches_and_ambiguous_or_unknown_results(self):
        ref = self.reference.encode()
        canonical = f'<link rel="canonical" href="https://{HOST}/fr/_{self.reference}">'.encode()
        rows = (self.page().replace(b"/fr/_" + ref, b"/fr/_different"), self.page().replace(ref+b"</td>", b"different</td>"),
                canonical + self.page(), self.page("Unknown outcome"), self.page(stamp="31-02-2026"),
                self.page().replace("octroyé".encode(), "refusé".encode()),
                self.page() + "<tr><th>Décision (notification)</th><td>01-01-2000</td></tr>".encode())
        for case in rows:
            with self.subTest(), self.assertRaises(SubmissionStatusError):
                parse_permit(case, self.reference)

    def test_rejects_other_case_types_before_connecting(self):
        with self.assertRaises(ValueError):
            BrusselsPlanningPermit().status(self.reference.replace("/PU/", "/PE/"))
