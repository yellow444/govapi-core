import hashlib
import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from adapters.andorra_ombudsman import AD_STATES, ComplaintReports, binding, complaint_rows, selector
from adapters.submission_status import SubmissionStatusError


class ComplaintHistory(TestCase):
    def test_exact_row_in_six_column_table(self):
        prefix = ["99001/22", "QUEIXA", "INSTÀNCIA\nDE PART", "Example body", "private subject"]
        row = prefix + ["ACORD RESOLUCIÓ FAVORABLE A L’ADMINISTRACIÓ"]
        self.assertEqual(complaint_rows([[row]])[row[0]], ("Example body", "administration"))
        for column, change in [(1, "INFORMATIU"), (2, "D’OFICI"), (3, "")]:
            invalid = row.copy()
            invalid[column] = change
            self.assertIsNone(complaint_rows([[invalid]])[row[0]])
        self.assertIsNone(complaint_rows([[row], [row]])[row[0]])
        self.assertFalse(complaint_rows([[prefix]]))
        unknown = complaint_rows([[prefix + ["EN TRÀMIT?"]]])
        self.assertEqual(unknown[row[0]], ("Example body", None))

    def test_matching_subject_body_and_pinned_bytes_for_every_read(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            editions = []
            for year in (2022, 2023):
                data = f"%PDF-synthetic-{year}".encode()
                (path / f"report-{year}.pdf").write_bytes(data)
                editions.append(f"{year}:" + hashlib.sha256(data).hexdigest())
            short = "99001/22|" + editions[0]
            both = short + "|" + editions[1]
            self.assertEqual(binding(short), binding(both))
            self.assertNotEqual(binding(both), binding(both.replace("99001/", "99002/")))
            with patch("adapters.andorra_ombudsman.read_annex", side_effect=[("same body", "pending"), ("same body", "complainant")]):
                reader = ComplaintReports(directory)
                result = reader.status(both)
                self.assertEqual(result["published_history"], [{"report_year": 2022, "status": AD_STATES["pending"]},
                                                                {"report_year": 2023, "status": AD_STATES["complainant"]}])
                self.assertEqual(result["state"], AD_STATES["complainant"])
                self.assertEqual(result["events"], [])
                self.assertNotIn("99001", str(result))
                self.assertNotIn("same body", str(result))
            for second in (None, ("other body", "complainant"), ("same body", None)):
                with patch("adapters.andorra_ombudsman.read_annex", side_effect=[("same body", "pending"), second]):
                    with self.assertRaises(SubmissionStatusError):
                        ComplaintReports(directory).status(both)
            (path / "report-2022.pdf").write_bytes(b"changed")
            with self.assertRaises(SubmissionStatusError):
                reader.status(short)
            for bad in (both + "|" + editions[1], "99001/22|" + "|".join(reversed(editions)),
                        short + "|" + editions[0], short.replace("/22", "/23"), short.replace("2022:", "2024:")):
                with self.assertRaises(ValueError):
                    selector(bad)
