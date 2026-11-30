"""Exercise the local MDEX pilot with a simulated provider and no real credentials."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timezone
from email.message import Message
from http.client import RemoteDisconnected
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from uuid import uuid4
from xml.etree import ElementTree as ET

from adapters import caricom_mdex as mdex
from adapters.provider_status import COUNTRY_ADAPTERS, ProviderStatuses


def template():
    return {"destination": "dm", "voyage_number": "TESTVOYAGE01", "vessel_registration": "TESTREG01",
            "created_utc": "2030-04-04T10:00:00Z", "departure_utc": "2030-04-04T14:00:00Z",
            "arrival_utc": "2030-04-04T22:00:00Z", "receipt_mailbox": "operator@example.invalid",
            "voyage_operator_id": 7, "synthetic_only": True, "operator_controls_all_recipients": True}


def receipt(notice, data):
    return {"transactionId": str(uuid4()), "sandbox": True, "type": "VOYAGE", "referenceId": notice,
            "id": 12, "status": "SUCCESS", "agentId": None, "voyageOperatorId": data["voyage_operator_id"],
            "receiptEmailSuccessful": False, "receiptEmailFailedRecipients": [data["receipt_mailbox"]]}


class PilotTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        self.data = template()
        self.write()
        self.pilot = mdex.MdexPilot(self.directory, "demo-test-key")
        self.notice = "MOCK-NOTICE-1"

    def write(self):
        (self.directory / "synthetic-voyage.json").write_text(json.dumps(self.data))

    def test_transport_routes_bind_to_sandbox(self):
        payload = receipt(self.notice, self.data)
        with patch.object(mdex, 'HTTPSConnection') as factory:
            reply = factory.return_value.getresponse.return_value.__enter__.return_value
            reply.status = 200
            reply.headers = Message()
            reply.headers['Content-Type'] = 'application/json; charset=utf-8'
            reply.read.side_effect = [json.dumps(self.notice).encode(), json.dumps(payload).encode()]
            result = self.pilot.send_one()
            calls = factory.return_value.request.call_args_list
            self.assertEqual([(c.args[0], c.args[1]) for c in calls], [
                ('POST', mdex.NOTICE + '?sandbox=true'), ('POST', mdex.UPLOAD + '?sandbox=true')])
            self.assertTrue(all(c.args == ('api.carimdex.org',) for c in factory.call_args_list))
            self.assertTrue(all(c.args[3]['X-API-Key'] == 'demo-test-key' for c in calls))
            self.assertEqual(json.loads(calls[0].args[2]), mdex.schedule(self.data))
            xml = mdex.manifest(self.data, self.notice)
            self.assertIn(xml, calls[1].args[2])
            tree = ET.fromstring(xml)
            self.assertEqual(tree.findtext('./NOTICE_DETAILS/NOTICE_ID'), self.notice)
            self.assertEqual(tree.findtext('./NOTICE_DETAILS/INITIAL_SCHEDULE/VOYAGE_NUMBER'), self.data['voyage_number'])
            self.assertEqual(tree.findtext('./APIS/VOYAGE/NONCREW_COUNT'), '0')
            self.assertEqual(tree.findtext('./APIS/CREW_LIST/CREW/LAST_NAME'), 'SYNTHETIC')
            self.assertEqual({e.text for e in tree.findall('.//EMAIL')}, {self.data['receipt_mailbox']})
            self.assertEqual(mdex.MdexPilot(self.directory, 'anotherKey').send_one(), result)
            self.assertEqual(len(factory.call_args_list), 2)
            self.assertEqual(result['state'], 'SUCCESS')
            self.assertIs(result['receipt_email_successful'], False)
            for private in (self.notice, payload['transactionId'], self.data['voyage_number'], self.data['receipt_mailbox']):
                self.assertNotIn(private, json.dumps(result))
            with self.assertRaises(ValueError):
                mdex.post_test(mdex.NOTICE + '?sandbox=false', 'key', '', b'')
            self.assertEqual(len(factory.call_args_list), 2)
            with closing(sqlite3.connect(self.pilot.db)) as db:
                saved_xml, saved_reply = db.execute('SELECT xml,raw_receipt FROM voyage').fetchone()
                self.assertEqual(saved_xml, xml)
                self.assertEqual(json.loads(saved_reply), payload)

    def test_uncertainty_at_either_stage_is_durable(self):
        for stage in ('notice', 'upload'):
            with self.subTest(stage=stage), TemporaryDirectory() as root:
                directory = Path(root)
                (directory / 'synthetic-voyage.json').write_text(json.dumps(self.data))
                expected = 1 if stage == 'notice' else 2
                result = [RemoteDisconnected()] if expected == 1 else [self.notice, RemoteDisconnected()]
                with patch.object(mdex, 'post_test', side_effect=result) as api:
                    pilot = mdex.MdexPilot(directory, 'key')
                    state = pilot.send_one()
                    self.assertIn('outcome unknown', state['state'])
                    self.assertEqual(mdex.MdexPilot(directory, 'key').send_one(), state)
                    self.assertEqual(api.call_count, expected)
                    with self.assertRaises(mdex.SubmissionStatusError):
                        pilot.status(watch=True)

    def test_concurrent_confirmation_and_offline_archive(self):
        success = receipt(self.notice, self.data)
        with patch.object(mdex, 'post_test', side_effect=[self.notice, success]) as api:
            with ThreadPoolExecutor(4) as executor:
                list(executor.map(lambda _: self.pilot.send_one(), range(12)))
            self.assertEqual(api.call_count, 2)
        pilot = mdex.MdexPilot(self.directory)
        state = pilot.status(watch=True)
        stamp = datetime.now(timezone.utc).isoformat()
        item = {'id': 'mdex:SUCCESS:email-no', 'subject': 'MDEX TEST receipt recorded · SUCCESS', 'received_at': stamp}
        feed = {'schema': 1, 'service': 'caricom-mdex', 'country': 'dm', 'environment': 'test', 'organization': 'demo-ops',
                'case_binding': [mdex.ALIAS, state['binding']], 'items': [item]}
        self.assertEqual(mdex.verify_archive(pilot, feed, None)['items'], [item])
        for wrong in ({'environment': 'prod'}, {'country': 'gd'}, {'case_binding': [mdex.ALIAS, 'a'*64]},
                      {'items': [{**item, 'id': 'mdex:FAILED:email-no'}]}, {'items': [{**item, 'id': 'mdex:SUCCESS:email-yes'}]}):
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                mdex.verify_archive(pilot, {**feed, **wrong}, None)

    def test_every_outcome_needs_original_transaction(self):
        original = receipt(self.notice, self.data)
        for outcome in mdex.OUTCOMES:
            _, read, _ = mdex.receipt_fields({**original, 'status': outcome}, self.notice, self.data['voyage_operator_id'])
            self.assertEqual(read, outcome)
        for wrong in ({'sandbox': False}, {'type': 'FLIGHT'}, {'referenceId': 'other'}, {'transactionId': 'x'},
                      {'voyageOperatorId': 9}, {'agentId': 3}, {'receiptEmailSuccessful': 1}, {'id': True}):
            with self.subTest(wrong=wrong), self.assertRaises((ValueError, KeyError)):
                mdex.receipt_fields({**original, **wrong}, self.notice, self.data['voyage_operator_id'])
        with patch.object(mdex, 'post_test', side_effect=[self.notice, {**original, 'referenceId':'other'}]) as api:
            self.assertIn('outcome unknown', self.pilot.send_one()['state'])
            self.assertFalse(self.pilot.send_one()['mdex_receipt'])
            self.assertEqual(api.call_count, 2)

    def test_supported_destinations_and_private_template(self):
        with patch.object(mdex, 'post_test') as api:
            for country, port in mdex.COUNTRIES.items():
                data = {**self.data, 'destination':country}
                self.assertEqual(ET.fromstring(mdex.manifest(data, self.notice)).findtext('./APIS/SCHEDULE/ARRIVE/PORT_CODE'), port)
            statuses = ProviderStatuses(None, {})
            with self.assertRaises(ValueError):
                statuses.attach_mdex(self.pilot, {})
            statuses.providers['dm'] = (object(), ValueError, 'Planning', {'my-plan': 'case'})
            statuses.attach_mdex(self.pilot, {'dm': {'status_adapter':COUNTRY_ADAPTERS['dm']}})
            self.assertEqual(statuses.list('dm')['references'], ['my-plan', mdex.ALIAS])
            self.assertEqual(statuses.status('dm', mdex.ALIAS)['state'], 'Prepared')
            for field, value in (('destination','us'),('receipt_mailbox','one@here.test,two@there.test'),
                                 ('synthetic_only', False), ('operator_controls_all_recipients', False), ('passengers', ['real'])):
                self.data = {**template(), field:value}
                self.write()
                with self.assertRaises(ValueError):
                    mdex.MdexPilot(self.directory, 'key')
            self.data = {**template(), 'destination':'gd'}
            self.write()
            with self.assertRaises(ValueError):
                mdex.MdexPilot(self.directory, 'key')
            api.assert_not_called()
