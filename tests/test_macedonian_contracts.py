import csv
from pathlib import Path
import tempfile
import unittest

from adapters.macedonian_contracts import COLUMNS, MacedonianContract
from adapters.submission_status import SubmissionStatusError


class MacedonianContractTests(unittest.TestCase):
    def test_same_number_can_identify_multiple_contracts(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "skluceni-dogovori-za-javni-nabavki_esjn_2025.csv"
            process = "0" * 5 + "/2025"
            with path.open("w", encoding="utf-16", newline="") as stream:
                writer = csv.writer(stream, delimiter=";")
                writer.writerow(COLUMNS)
                for supplier in ("Example A", "Example B", "Example B"):
                    writer.writerow([process, "Fictional-1", supplier, "2025-12-30", "2026-01-05"])
            reader = MacedonianContract(tmp)
            ref = f"2025|{process}|Fictional-1"
            result = reader.status(ref + "|Example A")
            self.assertEqual(result["contract_date"], "2025-12-30")
            self.assertEqual(result["bureau_dispatch_date"], "2026-01-05")
            self.assertNotIn("Example A", str(result))
            for invalid in (ref, ref + "|Example B", ref + "|Unlisted"):
                with self.assertRaises(SubmissionStatusError):
                    reader.status(invalid)
