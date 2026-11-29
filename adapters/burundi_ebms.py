"""Read one already registered Burundi EBMS invoice on OBR's test server."""

from datetime import datetime
import json
import re

from adapters.lusophone_fiscal import read_json
from adapters.submission_status import SubmissionStatusError, bearer_token


class EbmsTestInvoice:
    def __init__(self, token):
        self.token = bearer_token(token)

    def status(self, reference):
        if not isinstance(reference, str) or len(reference) > 90 or not reference.isprintable():
            raise ValueError("Use the invoice identifier printed by the TEST billing system.")
        parts = reference.split("/")
        if (len(parts) != 4 or not all(part and part == part.strip() for part in parts)
                or not re.fullmatch(r"[0-9]{14}", parts[2]) or len(parts[3]) > 30):
            raise ValueError("Expected an EBMS taxpayer, system, timestamp and invoice number.")
        taxpayer, _, timestamp, number = parts
        datetime.strptime(timestamp, "%Y%m%d%H%M%S")
        reply = read_json(
            "ebms.obr.gov.bi:9443", "POST", "/ebms_api/getInvoice/",
            {"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"},
            json.dumps({"invoice_identifier": reference}).encode(),
        )
        result = reply.get("result")
        invoices = result.get("invoices") if isinstance(result, dict) else None
        if reply.get("success") is not True or not isinstance(invoices, list) or len(invoices) != 1:
            raise SubmissionStatusError("EBMS did not confirm one matching invoice.")
        invoice = invoices[0]
        if (not isinstance(invoice, dict) or invoice.get("invoice_identifier") != reference
                or invoice.get("tp_TIN") != taxpayer or invoice.get("invoice_number") != number):
            raise SubmissionStatusError("EBMS returned a different invoice.")
        if "cancelled_invoice" not in invoice:
            return {"state": "Invoice on file", "events": []}
        flag = invoice["cancelled_invoice"]
        if flag == "Y":
            return {"state": "Invoice marked cancelled", "events": []}
        if flag == "N":
            return {"state": "Invoice marked not cancelled", "events": []}
        raise SubmissionStatusError("Unrecognized EBMS cancellation flag.")
