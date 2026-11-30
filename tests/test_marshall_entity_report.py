from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adapters import marshall_entity_report as mh
from adapters.submission_status import SubmissionStatusError
from public_case_watch import mh_report_key


NUMBER = "800000000"
NAME = "EXAMPLE PACIFIC BUSINESS CORP."
DAY = "2092-06-19"
STAMP = "2099-12-01T12:30:01Z"
TEXT = "\n".join([*mh.HEADER, mh.AS_OF + "01-DEC-2099 12:30:01 PM", "(GMT +00:00)",
                  "Entity Number: " + NUMBER, "Entity Name: " + NAME, "Entity Type: Corporation",
                  "Entity Status: Active", "Existence Date: 19-JUN-2092", "REGISTERED AGENT INFORMATION",
                  "Name: Example registered agent"])


class MarshallReportTests(unittest.TestCase):
    def test_dates_and_midnight(self):
        status = mh.report_status(TEXT, NUMBER, NAME, DAY, STAMP)
        self.assertEqual((status["state"], status["existence_date"], status["report_as_of"]), (mh.MH_ACTIVE, DAY, STAMP))
        midnight = STAMP.replace("T12", "T00")
        self.assertEqual(mh.report_status(TEXT.replace(" PM", " AM"), NUMBER, NAME, DAY, midnight)["report_as_of"], midnight)

    def test_identity_scope_and_printed_time(self):
        for text, number, name, day, stamp in (
            (TEXT, NUMBER + "1", NAME, DAY, STAMP), (TEXT, NUMBER, "EXAMPLE PACIFIC", DAY, STAMP),
            (TEXT, NUMBER, "Example registered agent", DAY, STAMP), (TEXT, NUMBER, NAME, "2092-06-18", STAMP),
            (TEXT, NUMBER, NAME, DAY, STAMP.replace("T12", "T00")), (TEXT + "\nEntity Name: OTHER", NUMBER, NAME, DAY, STAMP),
            (TEXT.replace("GMT +00:00", "GMT -12:00"), NUMBER, NAME, DAY, STAMP),
            (TEXT.replace("Entity Type: Corporation", "Entity Type: Partnership"), NUMBER, NAME, DAY, STAMP),
            (TEXT.replace("Status: Active", "Status: Dissolved"), NUMBER, NAME, DAY, STAMP),
            (TEXT.replace("NOT A STATEMENT", "A STATEMENT"), NUMBER, NAME, DAY, STAMP),
            (TEXT.replace("19-JUN", "31-JUN"), NUMBER, NAME, DAY, STAMP),
        ):
            with self.subTest(text=text, number=number, name=name), self.assertRaises(SubmissionStatusError):
                mh.report_status(text, number, name, day, stamp)

    def test_pinned_file_and_date_selection(self):
        digest = sha256(b"%PDF-example").hexdigest()
        ref = "|".join([digest, NUMBER, NAME, DAY, STAMP])
        with TemporaryDirectory() as private:
            reader = mh.MarshallEntityReport(private)
            with self.assertRaises(SubmissionStatusError):
                reader.status(ref)
            (Path(private) / (digest + ".pdf")).write_bytes(b"%PDF-another document")
            with self.assertRaisesRegex(SubmissionStatusError, "pinned PDF"):
                reader.status(ref)
            with self.assertRaises(ValueError):
                reader.status(ref.replace(digest, "../other"))
        with self.assertRaises(ValueError):
            mh_report_key("2100-01-01", STAMP)
