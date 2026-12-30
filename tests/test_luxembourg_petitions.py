import unittest
from unittest.mock import patch

from adapters.luxembourg_petitions import LuxembourgPetition, binding, parse_stage


class LuxembourgPetitionTests(unittest.TestCase):
    def test_responsive_stages(self):
        title = "<title>Pétition n°3587 - Example</title>"
        panel = ('<petition-status-steps><p class="title">Seuil non atteint'
                 '<span class="visually-hidden">. Étape 2 sur 4</span></p></petition-status-steps>')
        self.assertEqual(parse_stage(title + panel * 2, "3587"), "Threshold not reached")
        for html in (title, title + panel + panel.replace("Seuil non atteint", "Collecte des signatures"),
                     title + panel.replace("Seuil non atteint", "Unknown"), title.replace("3587", "35870") + panel):
            with self.assertRaises((ValueError, KeyError)):
                parse_stage(html, "3587")

    def test_fixed_live_reference(self):
        for reference in ("3587", "public-example", "live:0", "live:03587", "live:3587?x"):
            with self.assertRaises(ValueError):
                binding(reference)
        self.assertNotEqual(binding("live:3587"), binding("live:4352"))
        with patch("adapters.luxembourg_petitions.live_stage", return_value="Collecting signatures") as stage:
            self.assertEqual(LuxembourgPetition().status("live:4352"),
                             {"state": "Collecting signatures", "events": []})
            stage.assert_called_once_with("4352")
