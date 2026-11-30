import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from uuid import uuid4
from xml.etree import ElementTree as ET

from adapters import isds_status as isds


class IsdsPilotTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.recipient = "t" + uuid4().hex[:6]
        self.password = uuid4().hex

    def sender(self):
        return isds.IsdsTestSender("test-account", self.password, self.root, self.recipient)

    def test_timeout_preserves_reservation_across_restart(self):
        with patch.object(isds, "_post_isds", side_effect=TimeoutError) as create:
            with self.assertRaises(ValueError):
                self.sender().send_one()
            self.assertEqual(self.sender().send_one(True)["state"], "Outcome unknown")
            self.assertEqual(self.sender().send_one(True)["state"], "Outcome unknown")
            self.assertEqual(create.call_count, 1)
        self.assertFalse((self.root / isds.RECEIPT).exists())

    def test_replay_requires_original_recipient_and_sender_reference(self):
        message_id = str(uuid4().int % 100000000 + 1)
        sender = self.sender()
        mock_reply = (
            f'<s:Envelope xmlns:s="{isds.SOAP}" xmlns:i="{isds.ISDS}"><s:Body><i:CreateMessageResponse>'
            f'<i:dmID>{message_id}</i:dmID><i:dmStatus><i:dmStatusCode>0000</i:dmStatusCode>'
            '</i:dmStatus></i:CreateMessageResponse></s:Body></s:Envelope>'
        ).encode()
        with patch.object(isds, "_post_isds", return_value=mock_reply) as create:
            self.assertEqual(sender.send_one(True)["state"], "Submitted")
            operation = json.loads((self.root / isds.RESERVATION).read_text())["operation"]
            delivery = ET.fromstring(
                f'<dmDelivery xmlns="{isds.ISDS}"><dmDm><dmID>{message_id}</dmID>'
                f'<dbIDRecipient>{self.recipient}</dbIDRecipient><dmSenderRefNumber>{operation}</dmSenderRefNumber>'
                '</dmDm><dmMessageStatus>4</dmMessageStatus></dmDelivery>'
            )
            with patch.object(sender.reader, "_delivery", return_value=delivery) as fetch:
                self.assertEqual(sender.send_one(True)["state"], "Available in recipient mailbox")
                fetch.assert_called_once_with(message_id)
                for field in ("dbIDRecipient", "dmSenderRefNumber"):
                    with self.subTest(field=field):
                        node = delivery.find(f"isds:dmDm/isds:{field}", isds.NS)
                        original = node.text
                        node.text = "unrelated"
                        with self.assertRaises(isds.IsdsStatusError):
                            sender.send_one(True)
                        node.text = original
            self.assertEqual(create.call_count, 1)

    def test_rejects_operation_directory_in_git(self):
        (self.root / ".git").mkdir()
        with self.assertRaises(ValueError):
            isds.operation_directory(self.root / "private" / "state")
