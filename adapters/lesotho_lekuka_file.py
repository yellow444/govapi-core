"""Read a single previously submitted offline file at the Lekuka device TEST gateway."""
from contextlib import closing
from datetime import date
from http.client import HTTPException, HTTPSConnection
import json
import os
from pathlib import Path
import re
import ssl
from urllib.parse import urlencode

from adapters.ocds_archive import unique_fields
from adapters.submission_status import SubmissionStatusError


HOST = "lekukaapi.rsl.org.ls"
SOURCE_URL = "https://lekukaapi.rsl.org.ls:8443/swagger/"
STATES = {
    "WaitingForPreviousFile": "Lekuka is waiting for the previous offline file",
    "InProgress": "Lekuka is processing the offline file",
    "CompleteSuccessful": "Lekuka completed processing the offline file",
    "FailedWithErrors": "Lekuka reported errors processing the offline file",
}


def file_selection(reference):
    parts = reference.split("|")
    if len(parts) != 8 or parts[:2] != ["file", "test"]:
        raise ValueError("Select one existing Lekuka TEST file using the original upload acknowledgement.")
    device, operation, day, seq, first, last = parts[2:]
    if (not all(re.fullmatch(r"0|[1-9][0-9]{0,9}", n) and int(n) <= 2147483647 for n in (device, day, seq))
            or device == "0"
            or not re.fullmatch(r"[!-~]{1,100}", operation)
            or not all(re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value) for value in (first, last))):
        raise ValueError("Check the original device, upload operation, day number, sequence and ISO dates.")
    if not 0 <= (date.fromisoformat(last) - date.fromisoformat(first)).days < 100:
        raise ValueError("Select a Lekuka upload window of one to 100 calendar days.")
    return int(device), operation, int(day), int(seq), first, last


def device_tls():
    def private_path(variable):
        path = Path(os.environ.get(variable, "")).expanduser().resolve()
        if not path.is_file() or any((parent / ".git").exists() for parent in path.parents):
            raise ValueError
        return path

    context = ssl.create_default_context()
    context.load_cert_chain(private_path("GOVAPI_LS_DEVICE_CERT_FILE"), private_path("GOVAPI_LS_DEVICE_KEY_FILE"),
                            password=lambda: os.environ.get("GOVAPI_LS_DEVICE_KEY_PASSWORD", ""))
    return context


def read_file_status(reference):
    device, operation, day, seq, first, last = file_selection(reference)
    headers = {"Accept": "application/json", "DeviceModelName": os.environ.get("GOVAPI_LS_DEVICE_MODEL", ""),
               "DeviceModelVersion": os.environ.get("GOVAPI_LS_DEVICE_VERSION", "")}
    if not all(re.fullmatch(r"[ -~]{1,100}", value) and value.strip() for value in headers.values()):
        raise SubmissionStatusError("Configure the offline device model and version registered with RSL.")
    try:
        context = device_tls()
    except (ValueError, OSError):
        raise SubmissionStatusError("Configure the registered TEST device's local certificate and matching private key.") from None
    query = urlencode({"OperationID": operation, "FileUploadedFrom": first + "T00:00:00",
                       "FileUploadedTill": last + "T23:59:59.9999999", "Limit": 2})
    try:
        with closing(HTTPSConnection(HOST, 8443, timeout=12, context=context)) as client:
            client.request("GET", f"/Device/v1/{device}/SubmittedFileList?" + query, headers=headers)
            with client.getresponse() as response:
                if response.status != 200:
                    raise SubmissionStatusError(f"Lekuka TEST returned HTTP {response.status} for the file inquiry.")
                raw = response.read(1024 * 1024 + 1)
                if len(raw) > 1024 * 1024 or response.headers.get_content_type() != "application/json":
                    raise ValueError
                result = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_fields)
        if type(result["total"]) is not int or result["total"] != 1 or not isinstance(result["rows"], list):
            raise ValueError
        row, = result["rows"]
        if (row["operationId"] != operation or any(type(row[key]) is not int or row[key] != value
                for key, value in (("deviceId", device), ("dayNo", day), ("fileSequence", seq)))):
            raise ValueError
        code = row["fileProcessingStatus"]
        return {"state": STATES[code], "file_processing_status": code, "environment": "test",
                "environment_source": "provider-endpoint", "retrieval": "live", "events": [],
                "source": "Revenue Services Lesotho · offline file status", "source_url": SOURCE_URL}
    except (KeyError, TypeError, ValueError, RecursionError, HTTPException, OSError):
        raise SubmissionStatusError("The Lekuka TEST inquiry could not confirm the selected offline file.") from None
