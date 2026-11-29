"""Read movement of an operator-owned DAK in Bangladesh D-Nothi training."""

from contextlib import closing
from http.client import HTTPException, HTTPSConnection
import json
import re

from adapters.submission_status import BODY_LIMIT, SubmissionStatusError, bearer_token


class NothiTraining:
    def __init__(self, token):
        self.token = bearer_token(token)

    def status(self, reference):
        if not re.fullmatch(r"[0-9]{1,64}", reference):
            raise ValueError("Use a DAK receipt from your own training submission.")
        body = json.dumps({"token": self.token, "receive_no": reference})
        try:
            with closing(HTTPSConnection("training.nothi.gov.bd", timeout=12)) as connection:
                connection.request("POST", "/DakNagoriks/getTracking", body=body,
                                   headers={"Content-Type": "application/json", "Accept": "application/json"})
                with connection.getresponse() as response:
                    if response.status != 200:
                        raise SubmissionStatusError("The DAK tracking service could not return the movement history.")
                    raw = response.read(BODY_LIMIT + 1)
            if len(raw) > BODY_LIMIT:
                raise SubmissionStatusError("The DAK movement response exceeded the size limit.")
            payload = json.loads(raw)
        except (OSError, HTTPException, ValueError, RecursionError):
            raise SubmissionStatusError("Could not read DAK movement history over HTTPS.") from None
        if not isinstance(payload, dict) or payload.get("status") != "success":
            raise SubmissionStatusError("D-Nothi did not return a successful lookup.")
        rows = payload.get("data")
        if not isinstance(rows, list) or not rows:
            raise SubmissionStatusError("D-Nothi returned no movements.")
        latest = -1
        new_at_latest = False
        for row in rows:
            if not isinstance(row, dict) or row.get("dak_received_no") != reference:
                raise SubmissionStatusError("D-Nothi returned a movement for a different receipt.")
            sequence = row.get("dak_movement_sequence")
            if type(sequence) is not int or not 0 <= sequence <= 2_147_483_647:
                raise SubmissionStatusError("Unknown DAK movement sequence.")
            is_new = row.get("dak_view_status") == "New"
            if sequence > latest:
                latest, new_at_latest = sequence, is_new
            elif sequence == latest:
                new_at_latest = new_at_latest and is_new
        state = f"Movement step {latest}"
        if new_at_latest:
            state += " (new)"
        return {"state": state, "events": []}
