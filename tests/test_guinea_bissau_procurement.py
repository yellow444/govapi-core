import unittest

from adapters.guinea_bissau_procurement import lookup, procurement, selector
from public_case_watch import GW_STATES, gw_event

NUMBER = "0999/EXAMPLE/FINEX/2025"
AWARD = f"""Numero de Processo: {NUMBER} Data de Abertura de Proposta: 01/03/2025
Entidade Adjudicada:Example Ltd Valor Adjudicado:1.200 FCFA
Data de Registo: 02/03/2025
"""
CONTRACT = f"""Número de Concurso:{NUMBER} Número de Contrato:00999/DGCP/2025
Valor Adjudicado:1.200 FCFA Valor do Contrato:1.100 FCFA
Entidade Adjudicada:Example Ltd NIF:000000000
Data do Contrato:03-mar-2025 Data do Visto DGCP:04-mar-2025
"""
FOOTER = "Page 1 of 1"


class ProcurementTests(unittest.TestCase):
    def test_exact_join_and_absence(self):
        award = lookup([AWARD.replace(NUMBER, NUMBER + "1") + AWARD + FOOTER], NUMBER)
        contract = lookup([CONTRACT + FOOTER], NUMBER, True)
        result = procurement(award, contract)
        self.assertEqual(result["state"], GW_STATES["contract"])
        self.assertEqual(result["contract"]["amount_fcfa"], "1100")
        event = gw_event("1." + result["procurement"])
        self.assertEqual(event["visa_date"], "2025-03-04")
        self.assertNotIn("Example", result["procurement"])
        self.assertNotIn("000000000", result["procurement"])
        absent = lookup([CONTRACT + FOOTER], "0998/EXAMPLE/FINEX/2025", True)
        self.assertIsNone(absent)
        self.assertEqual(procurement(award, absent)["state"], GW_STATES["award"])

    def test_fail_closed(self):
        for page in (AWARD, AWARD * 2 + FOOTER, AWARD + "Page 1 of 2", FOOTER):
            with self.assertRaises(ValueError):
                lookup([page], NUMBER)
        for row in (CONTRACT.replace("Example", "Another"), CONTRACT.replace("1.200", "1.300"),
                    CONTRACT.replace("04-mar", "32-mar"), CONTRACT.replace("NIF:", "Other:")):
            with self.assertRaises(ValueError):
                procurement(AWARD, row)
        with self.assertRaises(ValueError):
            procurement(None, CONTRACT)
        with self.assertRaises(ValueError):
            selector(NUMBER + "?other")
