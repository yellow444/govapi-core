"""Confirm that myDATA DEV returns one transmitted invoice under its own MARK."""

import re
from urllib.parse import urlencode

from adapters.filing_soap import exchange, parse_xml
from adapters.submission_status import SubmissionStatusError


HOST = "mydataapidev.aade.gr"
NS = "{http://www.aade.gr/myDATA/invoice/v1.0}"


class MyDataReader:
    def __init__(self, user_id, subscription_key):
        if not all(re.fullmatch(r"[!-~]{1,512}", value) for value in (user_id, subscription_key)):
            raise ValueError("Use a registered myDATA development ERP user and subscription key.")
        self.headers = {"Accept": "application/xml", "aade-user-id": user_id,
                        "ocp-apim-subscription-key": subscription_key}

    def transmitted_invoice(self, reference, *, allow_empty=False):
        if not re.fullmatch(r"[1-9][0-9]{0,18}", reference) or int(reference) > 2**63 - 1:
            raise ValueError("Use the positive MARK assigned to the previously transmitted invoice.")
        # AADE specifies an exclusive lower bound and inclusive upper bound.
        query = urlencode({"mark": int(reference) - 1, "maxMark": reference})
        raw, _ = exchange(None, HOST, 443, "GET", "/RequestTransmittedDocs?" + query, self.headers)
        root = parse_xml(raw)
        if root.tag != NS + "RequestedDoc" or root.find(NS + "continuationToken") is not None:
            raise SubmissionStatusError("Expected a single myDATA result page.")
        if allow_empty and any(child.tag not in {NS + name for name in (
                "invoicesDoc", "cancelledInvoicesDoc", "incomeClassificationsDoc", "expensesClassificationsDoc",
                "paymentMethodsDoc")} for child in root):
            raise SubmissionStatusError("Unexpected data in the development invoice response.")
        if any(len(child) for child in root if child.tag != NS + "invoicesDoc"):
            raise SubmissionStatusError("Unexpected additional myDATA records in the single-MARK range.")
        containers = root.findall(NS + "invoicesDoc")
        if allow_empty and (not containers or len(containers) == 1 and not len(containers[0])):
            return None
        if len(containers) != 1 or len(containers[0]) != 1 or containers[0][0].tag != NS + "invoice":
            raise SubmissionStatusError("Expected one transmitted invoice in the requested range.")
        marks = containers[0][0].findall(NS + "mark")
        if len(marks) != 1 or len(marks[0]) or marks[0].text != reference:
            raise SubmissionStatusError("The transmitted invoice MARK does not match the configured reference.")
        return containers[0][0]

    def status(self, reference):
        self.transmitted_invoice(reference)
        return {"state": "Transmitted invoice present", "events": []}
