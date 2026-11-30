import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adapters.botswana_cca import BotswanaDecision, STATUTORY, decision_date
from adapters.submission_status import SubmissionStatusError


TRANSACTION = "the proposed acquisition of the shares of Example Target by Example Acquirer"
FIRST = (
    "MERGER DECISION NO 987 OF 2098\nDecision on the assessment of " + TRANSACTION.upper()
    + "\nIntroduction of the Merging Parties\nNotice is hereby given on the decision made by the "
    "Competition and Consumer Authority. The website publication date is 1 June 2099."
)
LAST = (
    "The Determination\nPursuant to the provision of section 53 of the Competition Act, the Authority has "
    "decided to unconditionally approve " + TRANSACTION + ".\n" + STATUTORY
    + "\nDated at Gaborone on this 23rd day of May 2098.\nExample Officer, Acting Chief Executive Officer, "
      "Competition and Consumer Authority"
)


class BotswanaDecisionTests(unittest.TestCase):
    def test_signed_decision_date_and_exact_transaction(self):
        for heading in ("NO 987 OF 2098", "No. 987:2098"):
            self.assertEqual(decision_date([FIRST.replace("NO 987 OF 2098", heading), LAST],
                             "987", "2098", TRANSACTION), "2098-05-23")
        approved = LAST.replace("has decided to unconditionally approve", "has unconditionally approved")
        self.assertEqual(decision_date([FIRST, approved], "987", "2098", TRANSACTION), "2098-05-23")

    def test_unsupported_source_or_disposition_fails_closed(self):
        for first, ending in (
                (FIRST.replace("NO 987", "NO 9870"), LAST),
                (FIRST.replace("987 OF 2098", "987 OF 2097"), LAST),
                (FIRST.replace("EXAMPLE ACQUIRER", "OTHER ACQUIRER"), LAST),
                (FIRST.replace("MERGER DECISION NO", "NOTICE OF PROPOSED MERGER NO"), LAST),
                (FIRST.replace("decision made", "notice received"), LAST),
                (FIRST, LAST.replace("Example Target", "Different Target")),
                (FIRST, LAST.replace("to unconditionally approve", "to conditionally approve")),
                (FIRST, LAST.replace("The Determination", "Background")),
                (FIRST, LAST.replace(STATUTORY, "Subject to conditions in the annex.")),
                (FIRST, LAST.replace("23rd day of May", "31st day of February")),
                (FIRST, LAST.replace("Dated at Gaborone", "Published online")),
                (FIRST, LAST.replace("Chief Executive Officer", "Website manager")),
                (FIRST + "\nMERGER DECISION NO 986 OF 2098", LAST)):
            with self.subTest(first=first, ending=ending), self.assertRaises(SubmissionStatusError):
                decision_date([first, ending], "987", "2098", TRANSACTION)

    def test_retained_file_digest_and_private_directory(self):
        with TemporaryDirectory() as local:
            root = Path(local)
            reader = BotswanaDecision(root)
            original = b"%PDF-synthetic changed copy"
            digest = hashlib.sha256(original).hexdigest()
            (root / (digest + ".pdf")).write_bytes(original + b"changed")
            with self.assertRaises(SubmissionStatusError):
                reader.status(f"987/2098|{digest}|{TRANSACTION}")
            for value in ("987/2098|../other.pdf|" + TRANSACTION, "bad"):
                with self.assertRaises(ValueError):
                    reader.status(value)
            (root / ".git").mkdir()
            with self.assertRaises(ValueError):
                BotswanaDecision(root)
