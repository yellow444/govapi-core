import unittest
from unittest.mock import patch

from adapters.luxembourg_petitions import LuxembourgPetition, binding, parse_petition


TITLE = "<title>Pétition n°3587 - Example</title>"
PANEL = """
<petition-status-steps><p class="title">Seuil non atteint
<span class="visually-hidden">. Étape 2 sur 4</span></p></petition-status-steps>
<p class="key-information-label">Date de dépôt</p><p class="key-information-value">21/02/2025</p>
<p class="key-information-label">Ouverture de la collecte de signatures</p>
<p class="key-information-value">10/10/2025</p>
<petition-signatures-details>
<p class="text">Après analyse, 257 signatures sont valides.</p>
<p class="label">Signatures comptabilisées</p>
<span class="current-value">260</span><span class="max-value">/ 4 500</span>
</petition-signatures-details>
"""


class LuxembourgPetitionTests(unittest.TestCase):
    def test_responsive_stages(self):
        self.assertEqual(parse_petition(TITLE + PANEL * 2, "3587"), {
            "state": "Threshold not reached", "filing_date": "2025-02-21", "collection_start": "2025-10-10",
            "electronic_signatures": None, "valid_signatures": 257, "threshold": 4500, "events": []})
        for html in (TITLE, TITLE + PANEL.replace("Seuil non atteint", "Unknown"),
                     TITLE.replace("3587", "35870") + PANEL):
            with self.assertRaises((ValueError, KeyError)):
                parse_petition(html, "3587")
        for old, new in (("260", "256"), ("257", "258"), ("4 500", "5 500"),
                         ("21/02/2025", "22/02/2025"), ("10/10/2025", "31/02/2025")):
            with self.assertRaises(ValueError):
                parse_petition(TITLE + PANEL + PANEL.replace(old, new), "3587")

    def test_electronic_count_including_zero(self):
        panel = PANEL.replace("Seuil non atteint", "Collecte des signatures").replace(
            "Signatures comptabilisées", "Signatures enregistrées").replace("260", "0")
        result = parse_petition(TITLE + panel, "3587")
        self.assertEqual(result["electronic_signatures"], 0)
        self.assertIsNone(result["valid_signatures"])

    def test_fixed_live_reference(self):
        for reference in ("3587", "public-example", "live:0", "live:03587", "live:3587?x"):
            with self.assertRaises(ValueError):
                binding(reference)
        self.assertNotEqual(binding("live:3587"), binding("live:4352"))
        with patch("adapters.luxembourg_petitions.live_petition") as stage:
            self.assertEqual(LuxembourgPetition().status("live:4352"), stage.return_value)
            stage.assert_called_once_with("4352")
