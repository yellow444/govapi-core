"""Read the certification status of one ERP invoice in the Republic of the Congo sandbox."""

from uuid import UUID

from adapters.submission_status import SubmissionStatusError, bearer_token, get_json


class SfecSandbox:
    def __init__(self, key):
        self.key = bearer_token(key)

    def status(self, reference):
        invoice_id = str(UUID(reference))
        if invoice_id != reference.lower():
            raise ValueError("Use the canonical UUID of a sandbox invoice.")
        invoice = get_json(
            "sandbox.api.sfec.gouv.cg", f"/api/v1/invoices/{invoice_id}",
            api_key=self.key, api_key_header="X-API-Key", body_limit=2 * 1024 * 1024,
        )
        returned_id = invoice.get("id")
        if not isinstance(returned_id, str) or returned_id.lower() != invoice_id:
            raise SubmissionStatusError("SFEC did not return the configured invoice.")
        if invoice.get("certification_status") != "certified":
            raise SubmissionStatusError("SFEC did not return a recognized certification result.")
        return {"state": "certified", "events": []}
