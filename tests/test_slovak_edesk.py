import json
import unittest
from unittest.mock import patch

from adapters.slovak_edesk import EdeskNotice, NOTICE_RECEIVED
from adapters.submission_status import SubmissionStatusError


class FakeResponse:
    status = 200

    def __init__(self, body):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def read(self, _limit):
        return self.body


class FakeConnection:
    def __init__(self, body):
        self.body = body
        self.request_args = None
        self.closed = False

    def request(self, *args, **kwargs):
        self.request_args = (args, kwargs)

    def getresponse(self):
        return FakeResponse(self.body)

    def close(self):
        self.closed = True


class SlovakEdeskTests(unittest.TestCase):
    consignment = "12345678-1234-4234-8234-123456789abc"

    def fixture(self, **overrides):
        message = {
            "id": 9001,
            "class": "ED_DELIVERY_NOTIFICATION",
            "type": "ED.DeliveryReportNotification",
            "parse_error": False,
            "delivery_notification": {
                "consignment": {"message_id": self.consignment},
                "received_at": "2026-11-30T10:15:00+01:00",
            },
        }
        message.update(overrides)
        return json.dumps(message).encode()

    def test_synthetic_notice_is_correlated_and_received_time_is_normalized(self):
        connection = FakeConnection(self.fixture())
        adapter = object.__new__(EdeskNotice)
        adapter.port = 19001
        with patch.object(adapter, "_authorization", return_value="Bearer synthetic"), \
             patch("adapters.slovak_edesk.HTTPConnection", return_value=connection) as connect:
            result = adapter.status(f"9001/{self.consignment}")

        self.assertEqual(result, {
            "state": "Delivery notice present",
            "events": [{"type": NOTICE_RECEIVED, "timestamp": "2026-11-30T09:15:00+00:00"}],
        })
        connect.assert_called_once_with("127.0.0.1", 19001, timeout=12)
        self.assertEqual(connection.request_args[0], ("GET", "/api/edesk/messages/9001"))
        self.assertEqual(connection.request_args[1]["headers"]["Authorization"], "Bearer synthetic")
        self.assertTrue(connection.closed)

    def test_mismatched_consignment_never_becomes_a_notice(self):
        body = self.fixture()
        message = json.loads(body)
        message["delivery_notification"]["consignment"]["message_id"] = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
        connection = FakeConnection(json.dumps(message).encode())
        adapter = object.__new__(EdeskNotice)
        adapter.port = 19001
        with patch.object(adapter, "_authorization", return_value="Bearer synthetic"), \
             patch("adapters.slovak_edesk.HTTPConnection", return_value=connection):
            with self.assertRaises(SubmissionStatusError):
                adapter.status(f"9001/{self.consignment}")


if __name__ == "__main__":
    unittest.main()
