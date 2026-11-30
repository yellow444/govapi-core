import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from adapters.submission_status import SubmissionStatusError
from adapters.uzbekistan_napp import HEADERS, TITLE, ORDER, NappExchange, binding, read_register


NAME = "Fictional Example Exchange"
FORM = "Limited Liability Company"
NUMBER = "CE #9999"
ISSUED = "2024-04-12"
REFERENCE = "|".join((NUMBER, NAME, FORM, ISSUED))
MEMO = ORDER + "9 April 2024, No. 999: the license was reissued due to a change of address."
ROW = (f"<tr><td>1</td><td><p><b>{NAME}</b><br>{FORM}</p><p>Example address</p></td><td>Fictional</td>"
       f"<td>{NUMBER}</td><td>12.04.2024</td><td>{MEMO}</td><td>Graphic</td></tr>")


def page(rows=ROW, archived="", category="CRYPTO-EXCHANGE"):
    headers = "<tr>" + "".join(f"<td>{s}</td>" for s in HEADERS) + "</tr>"
    return (f'<html><h3>{TITLE}</h3><div class="info-p"><table>{headers}'
            f'<tr><td colspan="7">{category}</td></tr>{rows}</table>'
            f'<p>Electronic registry of inactive licenses (2018-2026)</p><table>{headers}{archived}</table></div></html>').encode()


class NappTest(unittest.TestCase):
    def test_order_and_licence_dates(self):
        result = read_register(page(), REFERENCE.split("|"))
        self.assertEqual((result["order_date"], result["licence_issue_date"]), ("2024-04-09", ISSUED))
        self.assertIn("address", result["state"])
        alt = ROW.replace(MEMO, ORDER + "April 9, 2024, No. 999, license reissued due to the reorganization of the licensee")
        self.assertIn("reorganization", read_register(page(alt), REFERENCE.split("|"))["state"])

    def test_scope_and_identity(self):
        originals = (page(ROW + ROW), page("", ROW), page(category="CRYPTO-STORE"), page(ROW.replace(NAME, NAME+" II")),
                     page(ROW.replace(FORM, "Joint-Stock Company")), page(ROW.replace(NUMBER, "CE #9998")),
                     page(ROW.replace("12.04.2024", "11.04.2024")), page(ROW.replace("9 April", "13 April")),
                     page(ROW.replace(MEMO, MEMO + " Subsequent suspension.")), page()[:-8])
        for original in originals:
            with self.subTest(), self.assertRaises(SubmissionStatusError):
                read_register(original, REFERENCE.split("|"))

    def test_pinned_and_live(self):
        raw = page()
        digest = hashlib.sha256(raw).hexdigest()
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / f"{digest}.html"
            path.write_bytes(raw)
            with patch("adapters.uzbekistan_napp.fetch", return_value=raw) as request:
                reader = NappExchange(temporary)
                self.assertEqual(reader.status(REFERENCE)["retrieval"], "live")
                saved = REFERENCE + "|" + digest
                self.assertEqual(reader.status(saved)["retrieval"], "operator-saved")
                self.assertEqual(binding(REFERENCE), binding(saved))
                request.assert_called_once()
                path.write_bytes(raw + b"x")
                with self.assertRaises(SubmissionStatusError):
                    reader.status(saved)
