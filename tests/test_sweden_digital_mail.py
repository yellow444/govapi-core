"""Verify the Swedish TEST read contract using synthetic SOAP documents."""

import unittest
from unittest.mock import patch
from uuid import uuid4
from xml.etree import ElementTree as ET

from adapters import sweden_digital_mail as mm


class SwedishMailTests(unittest.TestCase):
    def setUp(self):
        self.sender = "16" + str(1).zfill(10)
        self.recipient = "16" + str(2).zfill(10)
        self.distribution = uuid4().hex
        self.ref = self.distribution + "|" + self.recipient

    def response(self, state="Delivered", routing="Digital", recipient=None):
        root = ET.Element(mm.SOAP + "Envelope")
        answer = ET.SubElement(ET.SubElement(root, mm.SOAP + "Body"), mm.V3 + "checkDistributionStatusResponse")
        row = ET.SubElement(answer, mm.V3 + "return")
        for tag, value in (("RecipientId", recipient or self.recipient), ("Type", routing), ("DeliveryStatus", state)):
            ET.SubElement(row, mm.MESSAGE + tag).text = value
        return root

    def test_only_status_operation_can_be_sent(self):
        with patch.object(mm, "client_context", return_value=object()) as tls:
            client = mm.MinaMessageStatus(self.sender, "local-cert", "local-key", None, {"my-letter": self.ref})
        tls.assert_called_once_with("local-cert", "local-key", None)
        for state, label in mm.STATES.items():
            with patch.object(mm, "exchange", return_value=(ET.tostring(self.response(state)), "text/xml")) as send:
                status = client.status(self.ref)
            self.assertEqual(status, {"state": label, "events": []})
            context, host, port, method, path, headers, body = send.call_args.args
            self.assertIs(context, client.context)
            self.assertEqual((host, port, method, path), (mm.HOST, 443, "POST", "/webservice/mmacc/Message/v3"))
            self.assertEqual(headers["SOAPAction"], '""')
            query = ET.fromstring(body).find(mm.SOAP + "Body")[0]
            self.assertEqual(query.tag, mm.V3 + "checkDistributionStatus")
            self.assertEqual([(n.tag, n.text) for n in query],
                             [(mm.V3 + "senderId", self.sender), (mm.V3 + "distributionId", self.distribution)])

    def test_rejects_unmatched_or_ambiguous_results(self):
        batch = self.response()
        answer = batch.find(mm.SOAP + "Body")[0]
        answer.append(answer[0])
        for document in (batch, self.response(recipient=self.sender), self.response(routing="Paper"), self.response("Unrecognized")):
            with self.assertRaises(mm.SubmissionStatusError):
                mm.read_status(ET.tostring(document), self.recipient)
