from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from email.message import Message
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch

from adapters import cyprus_notify as cy


class CyprusNotifyTests(unittest.TestCase):
    def pilot(self, directory, account="test-account", recipient="operator@example.invalid", password="example-only"):
        return cy.CyprusNotifyPilot(directory, account, password, recipient)

    def test_response_contract(self):
        for code, request_id, body, kind, state in (
            (200, "synthetic-trace", b'{"MessageId":"Synthetic01"}', "application/json", cy.ACCEPTED),
            (200, "synthetic-trace", b'{}', "application/json", cy.NO_ID),
            (200, None, b'{"MessageId":"Synthetic01"}', "application/json", cy.INCOMPLETE),
            (200, "synthetic-trace", b'{"MessageId":"a","MessageId":"b"}', "application/json", cy.INCOMPLETE),
            (200, "synthetic-trace", b'{"MessageId":" invalid "}', "application/json", cy.INCOMPLETE),
            (200, "synthetic-trace", b'{' * 8193, "application/json", cy.INCOMPLETE),
            (200, "synthetic-trace", b'{}', "text/html", cy.INCOMPLETE),
            (401, "synthetic-trace", b'{}', "application/json", cy.REJECTED),
            (500, "synthetic-trace", b'{}', "application/json", cy.UNKNOWN),
        ):
            with self.subTest(code=code, body=body[:30]), patch.object(cy, "HTTPSConnection") as connection:
                response = MagicMock(status=code, headers=Message())
                response.headers["Content-Type"] = kind
                if request_id:
                    response.headers["X-RequestID"] = request_id
                response.read.return_value = body
                connection.return_value.getresponse.return_value.__enter__.return_value = response
                observed, http_code, trace, message_id = cy.submit("department", "example-only", "op@example.invalid")
                self.assertEqual((observed, http_code, trace), (state, code, request_id))
                if state == cy.ACCEPTED:
                    self.assertEqual(message_id, "Synthetic01")
                connection.assert_called_once_with(cy.HOST, 8444, timeout=12)
                method, route, request, headers = connection.return_value.request.call_args.args
                self.assertEqual((method, route), ("POST", "/api/v1.0/notification/simple-message"))
                self.assertEqual(cy.json.loads(request), {"Body": cy.BODY, "Subject": cy.SUBJECT,
                                                        "Channel": "eMail", "Recipients": ["op@example.invalid"]})
                self.assertTrue(headers["Authorization"].startswith("Basic "))

    def test_concurrent_sends_restart_and_mailbox_binding(self):
        with TemporaryDirectory() as tmp, patch.object(cy, "submit", return_value=(cy.ACCEPTED, 200, "Trace", "Message")) as post:
            pilot = self.pilot(tmp)
            self.assertEqual(pilot.status(cy.PILOT)["state"], cy.NOT_SENT)
            with ThreadPoolExecutor(max_workers=6) as pool:
                list(pool.map(lambda unused: pilot.send_one(), range(6)))
            reopened = self.pilot(tmp, password="")
            self.assertEqual(reopened.status(cy.PILOT)["state"], cy.ACCEPTED)
            self.assertEqual(self.pilot(tmp).send_one(), {"state": cy.ACCEPTED})
            self.assertEqual(pilot.archive_binding(), reopened.archive_binding())
            post.assert_called_once()
            with self.assertRaises(ValueError):
                reopened.send_one()
            with self.assertRaises(ValueError):
                self.pilot(tmp, recipient="other@example.invalid")
            with self.assertRaises(ValueError):
                self.pilot(tmp, account="other-department")

    def test_uncertain_send_is_reserved_and_hidden_from_bell(self):
        with TemporaryDirectory() as tmp, patch.object(cy, "submit", side_effect=TimeoutError) as post:
            self.assertEqual(self.pilot(tmp).send_one()["state"], cy.UNKNOWN)
            self.assertEqual(self.pilot(tmp).send_one()["state"], cy.UNKNOWN)
            post.assert_called_once()
            with self.assertRaises(ValueError):
                self.pilot(tmp).archive_binding()
            with closing(sqlite3.connect(Path(tmp) / "cy-notify-test.sqlite3")) as db:
                self.assertEqual(db.execute("SELECT http_code, request_id, message_id FROM attempt").fetchone(), (None, None, None))

    def test_single_controlled_recipient(self):
        for recipient in ("", "one@example.invalid,two@example.invalid", "display <one@example.invalid>", "a@b.invalid\r\nX:z"):
            with self.subTest(recipient=recipient), self.assertRaises(ValueError):
                cy.mailbox(recipient)
