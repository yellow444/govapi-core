from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from adapters import eswatini_intention as sz
from adapters.submission_status import SubmissionStatusError

TENDER = "EXAMPLE-17/2099"
SUPPLIER = "Example Engineering Ltd"
DAY = "2099-05-04"
TEXT = f"""{sz.HEADING}
DATE OF FIRST PUBLICATION OF 4th May 2099
THIS NOTICE
TENDER No. {TENDER}
APPROVAL AUTHORITY Controlling Officer
PROCURING ENTITY {sz.ISSUER}
REQUESTING ENTITY {sz.ISSUER}
A contract award decision for the above-cited tender has been reached.
{sz.BEST}
NAME OF TENDERER {SUPPLIER}
NATIONALITY Example
Under the notice, the above contract award decision does not constitute a contract.
{sz.OTHER}
Example runner-up
"""


class IntentionTests(unittest.TestCase):
    def test_first_publication_and_selected_bidder(self):
        result = sz.published_notice(TEXT, TENDER, SUPPLIER, DAY)
        self.assertEqual((result["notice_published_on"], result["state"]), (DAY, sz.SZ_NOTICE))
        self.assertEqual(result["events"], [])
        second = TEXT.replace("PUBLICATION OF", "PUBLICATION").replace("\nTHIS NOTICE", "\nOF THIS NOTICE")
        self.assertEqual(sz.published_notice(second, TENDER, SUPPLIER, DAY), result)

    def test_ambiguity_and_wrong_fields(self):
        for text, tender, supplier, day in (
            (TEXT, TENDER, "Example runner-up", DAY),
            (TEXT, TENDER, SUPPLIER, "2099-05-05"),
            (TEXT, "EXAMPLE-71", SUPPLIER, DAY),
            (TEXT.replace("PROCURING ENTITY " + sz.ISSUER, "PROCURING ENTITY Other fund"), TENDER, SUPPLIER, DAY),
            (TEXT + sz.BEST, TENDER, SUPPLIER, DAY),
            (TEXT.replace("NATIONALITY", "NAME OF TENDERER Example runner-up\nNATIONALITY"), TENDER, SUPPLIER, DAY),
            (TEXT.replace("4th May", "4st May"), TENDER, SUPPLIER, DAY),
            (TEXT.replace("4th May", "31st February"), TENDER, SUPPLIER, DAY),
            (TEXT.replace("does not constitute", "constitutes"), TENDER, SUPPLIER, DAY),
        ):
            with self.subTest(tender=tender, supplier=supplier, day=day), self.assertRaises(SubmissionStatusError):
                sz.published_notice(text, tender, supplier, day)

    def test_source_path_and_document_hash(self):
        digest = sha256(b"%PDF-example").hexdigest()
        parts = ["historical/Example%20notice.pdf", digest, TENDER, SUPPLIER, DAY]
        ref = "|".join(parts)
        with patch.object(sz, "download_decision_pdf", return_value=b"%PDF-other") as fetch:
            with self.assertRaises(SubmissionStatusError):
                sz.EswatiniIntention().status(ref)
            fetch.assert_called_once_with("esppra.co.sz", "/documents/intentions/" + parts[0], "ESPPRA")
            for path in ("historical/../test.pdf", "https://example.org/file.pdf", "historical/file%2fother.pdf"):
                with self.assertRaises(ValueError):
                    sz.EswatiniIntention().status("|".join([path, *parts[1:]]))
        with TemporaryDirectory() as folder, patch.object(sz, "download_decision_pdf") as fetch:
            (Path(folder) / (digest + ".pdf")).write_bytes(b"%PDF-other")
            with self.assertRaises(SubmissionStatusError):
                sz.EswatiniIntention(folder).status(ref)
            fetch.assert_not_called()
