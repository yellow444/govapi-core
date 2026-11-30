"""Read one formal planning application from Barbados's public digital register."""

from datetime import datetime
import re
from urllib.parse import urlencode

from adapters.public_cases import one_record, public_json
from adapters.submission_status import SubmissionStatusError


HOST = "registers.townplanning.gov.bb"
SOURCE = "Barbados Planning and Development Department · Digital Registers"
REFERENCE = re.compile(r"[0-9]{4}/[0-9]{2}/(?:19|20)[0-9]{2}[A-Z]")
RECEIVED = re.compile(r"(?:19|20)[0-9]{2}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?Z")
STATES = {"submitted": "Submitted", "permitted": "Permitted"}


class BarbadosPlanning:
    def status(self, reference):
        reference = reference.upper()
        if not REFERENCE.fullmatch(reference):
            raise ValueError("Use the complete Barbados formal planning application reference.")
        query = urlencode({"q": reference, "b": ""})
        result = public_json(HOST, "/api/v1/register/search?" + query)
        if (not isinstance(result, dict) or type(result.get("total")) is not int or result["total"] != 1
                or result.get("query") != reference.replace("/", "_")):
            raise SubmissionStatusError("The register did not return one result for the exact reference.")
        row = one_record(result.get("data"))
        if row.get("referenceNo") != reference or row.get("fileType") != "Formal Application":
            raise SubmissionStatusError("The record did not match the selected formal planning application.")
        raw_state = row.get("status")
        state = STATES.get(raw_state.casefold()) if isinstance(raw_state, str) else None
        if state is None:
            raise SubmissionStatusError("The formal application has an unrecognized public status.")
        received = row.get("dateReceived")
        if not isinstance(received, str) or not RECEIVED.fullmatch(received):
            raise SubmissionStatusError("The register did not provide a supported receipt timestamp.")
        try:
            datetime.fromisoformat(received)
        except ValueError:
            raise SubmissionStatusError("The register receipt timestamp is invalid.") from None
        return {"state": state, "received_at": received, "source": SOURCE, "events": []}
