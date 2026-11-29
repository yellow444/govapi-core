"""Read the aggregate status of an owned Dialogporten TT02 dialog."""

from http.client import HTTPException, HTTPSConnection
import json
import re
from uuid import UUID


HOST = "platform.tt02.altinn.no"
PATH = "/dialogporten/api/v1/serviceowner/dialogs/"
STATES = frozenset({"NotApplicable", "InProgress", "Draft", "Awaiting", "RequiresAttention", "Completed"})
BODY_LIMIT = 2 * 1024 * 1024


class DialogportenError(Exception):
    """Dialogporten did not return a usable TT02 status."""


class DialogportenTest:
    def __init__(self, token):
        if not isinstance(token, str) or not re.fullmatch(r"[A-Za-z0-9._~+/-]+=*", token.strip()):
            raise ValueError("Set a Dialogporten TT02 service-owner access token.")
        self.token = token.strip()

    def status(self, reference):
        try:
            dialog_id = UUID(reference) if isinstance(reference, str) else None
        except ValueError:
            dialog_id = None
        if dialog_id is None or not dialog_id.int:
            raise ValueError("Use a valid Dialogporten TT02 dialog UUID.")

        connection = HTTPSConnection(HOST, timeout=12)
        try:
            connection.request("GET", PATH + str(dialog_id), headers={
                "Accept": "application/json",
                "Authorization": f"Bearer {self.token}",
            })
            with connection.getresponse() as response:
                if response.status != 200:
                    raise DialogportenError(f"Dialogporten TT02 returned HTTP {response.status}.")
                raw = response.read(BODY_LIMIT + 1)
                if len(raw) > BODY_LIMIT:
                    raise DialogportenError("Dialogporten TT02 returned an oversized response.")
                payload = json.loads(raw)
        except (OSError, HTTPException, ValueError):
            raise DialogportenError("Could not read data from Dialogporten TT02.") from None
        finally:
            connection.close()

        if not isinstance(payload, dict) or payload.get("id") != str(dialog_id):
            raise DialogportenError("Dialogporten TT02 returned an unexpected dialog.")
        state = payload.get("status")
        if not isinstance(state, str) or state not in STATES:
            raise DialogportenError("Dialogporten TT02 did not return a supported status.")
        return {"state": state, "events": []}
