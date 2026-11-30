from hashlib import sha256
import unittest
from unittest.mock import patch

from adapters import macao_dsal as dsal
from adapters.submission_status import SubmissionStatusError


TITLE = "Serviços para a unidade de teste"
COMPANY = "EMPRESA DE EXEMPLO, LIMITADA"
NAME = "20990201_AD001.pdf"
SAMPLE = "\n".join(("勞工事務局", "Direcção dos Serviços para os Assuntos Laborais", "書面諮詢 - 判給結果",
                    "Consulta escrita - Resultado da adjudicação", "頁數 Página 1 / 1", "編號 N.º A.D. 001/DSAL/2099",
                    "項目名稱 Denominação do projecto", "測試", TITLE, "判給日期 Data de adjudicação 01/02/2099",
                    *dsal.HEADERS, "1", "測試有限公司", COMPANY + " 120.00 7 日 dias", "- 完 Fim -"))


class MacaoDsalTests(unittest.TestCase):
    def test_single_corporate_award(self):
        result = dsal.decision(SAMPLE, dsal.FILENAME.fullmatch(NAME), TITLE, COMPANY)
        self.assertEqual(result, {"state": dsal.MACAO_AWARD, "source": dsal.MACAO_SOURCE,
                                  "decision_date": "2099-02-01", "events": []})

    def test_different_or_ambiguous_award_fails(self):
        for old, new in (("001/DSAL", "002/DSAL"), (TITLE, "Outra obra"), (COMPANY, COMPANY + " X"),
                         ("01/02/2099", "02/02/2099"), ("01/02/2099", "30/02/2099"),
                         ("Resultado da adjudicação", "Lista dos concorrentes"), ("120.00", "0.00"),
                         ("- 完 Fim -", "2\n另一公司\nOUTRA, LIMITADA 30.00 2 日 dias\n- 完 Fim -")):
            with self.subTest(changed=old), self.assertRaises(SubmissionStatusError):
                dsal.decision(SAMPLE.replace(old, new), dsal.FILENAME.fullmatch(NAME), TITLE, COMPANY)

    def test_pinned_original_and_fixed_host(self):
        digest = sha256(b"original").hexdigest()
        case = "|".join((NAME, digest, TITLE, COMPANY))
        with patch.object(dsal, "download_decision_pdf", return_value=b"%PDF-changed") as fetch:
            with self.assertRaises(SubmissionStatusError):
                dsal.MacaoDsalAward().status(case)
            fetch.assert_called_once_with(dsal.HOST, dsal.DIRECTORY + NAME, "DSAL")
            for invalid in (case.replace(NAME, "../" + NAME), case.replace(COMPANY, "PERSONAL NAME"),
                            case.replace(NAME, "https://example.invalid/" + NAME)):
                with self.assertRaises(ValueError):
                    dsal.MacaoDsalAward().status(invalid)
            self.assertEqual(fetch.call_count, 1)
