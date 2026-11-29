"""Read a Polish INT dispatch task or Malaysian sandbox invoice submission."""

from http.client import HTTPException, HTTPSConnection
import json
import re
from urllib.parse import quote


BODY_LIMIT = 256 * 1024


class SubmissionStatusError(Exception):
    """The test service did not return a usable status."""


def bearer_token(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9._~+/-]+=*", value):
        raise ValueError("Use a valid test access token.")
    return value


def path_reference(value):
    if not isinstance(value, str) or not 1 <= len(value) <= 120 or value in {".", ".."}:
        raise ValueError("Use a valid local reference.")
    if not value.isprintable() or any(char in value for char in "/\\?#"):
        raise ValueError("Use a single provider identifier.")
    return quote(value, safe="")


def get_json(host, path, token=None, *, api_key=None, api_key_header="Ocp-Apim-Subscription-Key", body_limit=BODY_LIMIT):
    auth = {api_key_header: api_key} if api_key is not None else {"Authorization": f"Bearer {token}"}
    connection = HTTPSConnection(host, timeout=12)
    try:
        connection.request("GET", path, headers={**auth, "Accept": "application/json"})
        with connection.getresponse() as response:
            if response.status != 200:
                raise SubmissionStatusError(f"The test service returned HTTP {response.status}.")
            raw = response.read(body_limit + 1)
            if len(raw) > body_limit:
                raise SubmissionStatusError("The test service returned an oversized response.")
            result = json.loads(raw)
    except (OSError, HTTPException, ValueError, RecursionError):
        raise SubmissionStatusError("Could not read a status from the test service.") from None
    finally:
        connection.close()
    if not isinstance(result, dict):
        raise SubmissionStatusError("Expected a status object from the test service.")
    return result


class EDoreczeniaInt:
    def __init__(self, token, mailbox):
        self.token = bearer_token(token)
        if not re.fullmatch(r"AE:PL-[0-9]{5}-[0-9]{5}-[A-Z]{5}-[0-9]{2}", mailbox):
            raise ValueError("Use the e-Delivery address assigned to your INT mailbox.")
        self.mailbox = mailbox

    def status(self, reference):
        task = path_reference(reference)
        path = f"/api/v3/{self.mailbox}/messages/tasks/{task}/status"
        payload = get_json("uaapi-int-ow.poczta-polska.pl", path, self.token)
        state = payload.get("messageTaskStatus")
        if state not in ("FINISHED", "PENDING"):
            raise SubmissionStatusError("Unknown dispatch task status.")
        return {"state": state, "events": []}


class MyInvoisSandbox:
    def __init__(self, token):
        self.token = bearer_token(token)

    def status(self, reference):
        batch = path_reference(reference)
        path = f"/api/v1.0/documentsubmissions/{batch}?pageNo=1&pageSize=1"
        payload = get_json("preprod-api.myinvois.hasil.gov.my", path, self.token)
        state = payload.get("overallStatus")
        if payload.get("submissionUid") != reference or not isinstance(state, str):
            raise SubmissionStatusError("Expected the configured invoice submission.")
        state = state.lower()
        if state not in ("in progress", "valid", "partially valid", "invalid"):
            raise SubmissionStatusError("Unknown invoice submission status.")
        return {"state": state, "events": []}
