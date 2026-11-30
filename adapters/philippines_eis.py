"""Read one invoice result from the Philippine BIR EIS certification system."""

import base64
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
from http.client import HTTPException, HTTPSConnection
import json
import os
import re
from threading import Lock
from time import monotonic, sleep

from adapters.submission_status import SubmissionStatusError


HOST = "eis-cert.bir.gov.ph"
KIND = "BIR EIS TEST invoice inquiry"
SOURCE = "Bureau of Internal Revenue · EIS Certification"
STATES = {
    "processing": "EIS submission processing",
    "unavailable": "EIS submission could not be processed",
    "verified": "Invoice passed EIS TEST verification",
    "failed": "Invoice failed EIS TEST verification",
}
ERROR_CODE = re.compile(r"SYN00[2-4]|ERR(?:00[1-7]|01[1-5]|999)")
REQUEST_GATE = Lock()
last_request = float("-inf")
BAD_RESULT = "The certification result does not match one selected submission and invoice."


def credentials(name, limit=128):
    value = os.environ.get("GOVAPI_PH_EIS_" + name, "")
    if not re.fullmatch(rf"[!-~]{{1,{limit}}}", value):
        raise ValueError("Configure the local EIS certification account and current session.")
    return value


def selected(reference):
    parts = reference.removeprefix("eis:").split("|")
    if len(parts) != 3 or not reference.startswith("eis:"):
        raise ValueError("Select the submit ID, acknowledgment and unique invoice ID.")
    submit, ack, uid = parts
    if (not re.fullmatch(r"[A-Z0-9]{8}-[0-9]{8}-[a-f0-9]{12}", submit)
            or not re.fullmatch(r"BIR-[0-9]{14}-[0-9A-Z]{5}", ack)
            or not re.fullmatch(r"[0-9]{8}[A-Z0-9]{16}", uid) or uid[8:16] != submit[:8]):
        raise ValueError("The selected EIS identifiers do not match the certification format.")
    datetime.strptime(submit[9:17], "%Y%m%d")
    datetime.strptime(uid[:8], "%Y%m%d")
    datetime.strptime(ack[4:18], "%Y%m%d%H%M%S")
    return submit, ack, uid


def binding(reference):
    submit, _, _ = selected(reference)
    account = credentials("ACCREDITATION_ID")
    if submit[:8] != account:
        raise ValueError("The selected submission belongs to another accreditation.")
    return hashlib.sha256(("ph|eis-test|" + "|".join((account, credentials("USER_ID"),
                            credentials("APPLICATION_ID"), reference))).encode()).hexdigest()


def unique_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate response fields.")
    return result


def inquiry(path, headers):
    global last_request
    # The certification service allows one API request per ten seconds (E19).
    if not REQUEST_GATE.acquire(blocking=False):
        raise SubmissionStatusError("Another BIR certification inquiry is pending.")
    try:
        delay = 10.1 - (monotonic() - last_request)
        if delay > 0:
            sleep(delay)
        last_request = monotonic()
    finally:
        REQUEST_GATE.release()
    connection = HTTPSConnection(HOST, timeout=8)
    try:
        connection.request("GET", path, headers=headers)
        response = connection.getresponse()
        if response.status != 200 or response.headers.get_content_type() != "application/json":
            raise SubmissionStatusError("BIR did not return a successful JSON inquiry response.")
        raw = response.read(65537)
        if len(raw) > 65536:
            raise SubmissionStatusError("The BIR response exceeds the single-invoice inquiry limit.")
        return json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields)
    except (OSError, HTTPException, UnicodeError, ValueError, RecursionError):
        raise SubmissionStatusError("The BIR inquiry could not be read.") from None
    finally:
        connection.close()


def read_result(reply, submit, ack, uid, account, user):
    data = reply.get("data") if isinstance(reply, dict) and reply.get("status") == "1" else None
    if (not isinstance(data, dict) or reply.get("errorDetails") or data.get("accreditationId") != account or data.get("userId") != user
            or data.get("refSubmitId") != submit or data.get("ackId") != ack):
        raise SubmissionStatusError(BAD_RESULT)
    stamp = data.get("responseDtm")
    try:
        if not isinstance(stamp, str) or datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%S").isoformat() != stamp:
            raise ValueError
    except ValueError:
        raise SubmissionStatusError("Expected the original EIS response time without an offset.") from None
    process = data.get("processStatusCode")
    counts = tuple(data.get(k) for k in ("totalCountQuantity", "successCountQuantity", "failCountQuantity"))
    documents = data.get("processedDocuments")
    if process in ("02", "03"):
        if (documents not in (None, []) or any(x is not None and type(x) is not int for x in counts)
                or counts[0] not in (None, 0, 1) or any(x not in (None, 0) for x in counts[1:])
                or (process == "03" and data.get("failReasonStatusCode") not in ("FRS001", "FRS002"))):
            raise SubmissionStatusError(BAD_RESULT)
        code = "processing" if process == "02" else "unavailable"
    elif process == "01" and isinstance(documents, list) and len(documents) == 1:
        doc = documents[0]
        if (not isinstance(doc, dict) or doc.get("invoiceUid") != uid or any(type(v) is not int for v in counts)
                or not isinstance(doc.get("resultStatusCode"), str)):
            raise SubmissionStatusError(BAD_RESULT)
        result = doc["resultStatusCode"]
        if result == "SUC001" and counts == (1, 1, 0):
            code = "verified"
        elif ERROR_CODE.fullmatch(result) and counts == (1, 0, 1):
            code = "failed"
        else:
            raise SubmissionStatusError(BAD_RESULT)
    else:
        raise SubmissionStatusError(BAD_RESULT)
    return {"kind": KIND, "source": SOURCE, "environment": "test", "state": STATES[code],
            "result_stage": code, "response_time_local": stamp, "events": []}


def status(reference):
    submit, ack, uid = selected(reference)
    account, user, app = (credentials(n) for n in ("ACCREDITATION_ID", "USER_ID", "APPLICATION_ID"))
    if submit[:8] != account:
        raise ValueError("Select an invoice from the configured EIS certification.")
    key, token = credentials("SESSION_KEY"), credentials("AUTH_TOKEN")
    if len(key) != 32:
        raise ValueError("Configure the current 32-character certification session key.")
    path = "/api/invoice_result/" + submit
    stamp = datetime.now(timezone(timedelta(hours=8))).strftime("%Y%m%d%H%M%S")
    signature = hmac.digest(key.encode(), (stamp + "GET" + path).encode(), "sha256")
    headers = {"accreditationId": account, "applicationId": app, "authToken": token, "datetime": stamp,
               "authorization": "Bearer " + base64.b64encode(signature).decode("ascii"), "Accept": "application/json",
               "Content-Type": "application/json; charset=utf-8"}
    return read_result(inquiry(path, headers), submit, ack, uid, account, user)
