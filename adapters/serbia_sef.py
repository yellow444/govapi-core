"""Read one existing sales invoice's status from the SEF demo environment."""

import re

from adapters.submission_status import SubmissionStatusError, get_json


HOST = "demoefaktura.mfin.gov.rs"
STATES = {"New", "Draft", "Sent", "Paid", "Mistake", "OverDue", "Archived", "Sending",
          "Deleted", "Approved", "Rejected", "Cancelled", "Storno", "Unknown"}


class SefStatus:
    def __init__(self, api_key):
        if not re.fullmatch(r"[!-~]{1,512}", api_key):
            raise ValueError("Use a SEF demo API key.")
        self.api_key = api_key

    def status(self, reference):
        if not re.fullmatch(r"[1-9][0-9]{0,18}", reference) or int(reference) > 2**63 - 1:
            raise ValueError("Use a positive SEF sales invoice ID.")
        payload = get_json(HOST, "/api/publicApi/sales-invoice?invoiceId=" + reference,
                           api_key=self.api_key, api_key_header="ApiKey")
        # The deployed OpenAPI uses camel case. The ministry's example uses Pascal case.
        if "invoiceId" in payload and "InvoiceId" not in payload and "Status" not in payload:
            invoice_id, state = payload["invoiceId"], payload.get("status")
        elif "InvoiceId" in payload and "invoiceId" not in payload and "status" not in payload:
            invoice_id, state = payload["InvoiceId"], payload.get("Status")
        else:
            raise SubmissionStatusError("Ambiguous SEF invoice response.")
        if type(invoice_id) is not int or invoice_id != int(reference) or not isinstance(state, str) or state not in STATES:
            raise SubmissionStatusError("The selected SEF invoice and status could not be confirmed.")
        return {"state": state, "events": []}
