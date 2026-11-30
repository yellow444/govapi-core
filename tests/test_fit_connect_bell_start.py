import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock

from adapters.fit_connect_bell import FitConnectBell


class FitConnectBellStartTests(TestCase):
    def test_isolated_importer_loads_its_own_modules_and_receives_no_provider_settings(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            checkout = root / "Bell checkout"
            checkout.mkdir()
            (checkout / "feed_builder.py").write_text(
                "def empty():\n"
                "    return dict(schema=1, country='de', environment='test', organization='office', items=[])\n"
            )
            importer = checkout / "bell.py"
            importer.write_text(
                "import json, os, sys\n"
                "from feed_builder import empty\n"
                "assert sys.flags.isolated and 'GOVAPI_FIXTURE' not in os.environ\n"
                "assert '--db' in sys.argv and ('--input' in sys.argv or '--read' in sys.argv)\n"
                "print(json.dumps(empty()))\n"
            )
            adapter = Mock(state=root / "pilot.sqlite", env={**os.environ, "GOVAPI_FIXTURE":"local"})
            bridge = FitConnectBell(adapter, importer, "office")
            self.assertEqual(bridge.read()["items"], [])
            adapter.bind_bell.assert_called_once_with("office")
