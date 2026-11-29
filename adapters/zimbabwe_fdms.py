"""Read the processing status of one previously uploaded file in ZIMRA FDMS TEST."""

from contextlib import closing
from datetime import date
from http.client import HTTPException, HTTPSConnection
import json
from pathlib import Path
import re
import ssl
from urllib.parse import urlencode


HOST = "fdmsapitest.zimra.co.zw"
LIMIT = 512 * 1024
STATES = {
    "FileProcessingInProgress": "Processing", "InProgress": "Processing",
    "FileProcessingIsSuccessful": "Processed successfully", "CompleteSuccessful": "Processed successfully",
    "FileProcessingWithErrors": "Processed with errors", "FailedWithErrors": "Processed with errors",
    "WaitingForPreviousFile": "Waiting for previous file",
}


class FdmsStatusError(Exception):
    """The submitted file's processing state could not be established."""


class FdmsFileTest:
    def __init__(self, device, model, version, certificate, private_key, password=None):
        if not re.fullmatch(r"[1-9][0-9]{0,9}", device) or int(device) > 2147483647:
            raise ValueError("Configure the number of an active FDMS TEST device.")
        if any(not re.fullmatch(r"[ -~]{1,100}", value) for value in (model, version)):
            raise ValueError("Configure the registered device model and version.")
        checkout = Path(__file__).resolve().parents[1]
        files = [Path(path).resolve() for path in (certificate, private_key)]
        if any(path.is_relative_to(checkout) or not path.is_file() for path in files):
            raise ValueError("Use TEST certificate and key files outside the Core checkout.")
        self.context = ssl.create_default_context()
        try:
            self.context.load_cert_chain(*files, password=lambda: password or "")
        except (OSError, ValueError):
            raise ValueError("Could not load the FDMS TEST device certificate and key.") from None
        self.device = int(device)
        self.headers = {"DeviceModelName": model, "DeviceModelVersion": version, "Accept": "application/json"}

    def status(self, reference):
        uploaded, separator, operation = reference.partition("/")
        if (not separator or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", uploaded)
                or not operation.isprintable() or not 1 <= len(operation) <= 60):
            raise ValueError("Use the local upload date and the original submitFile operation ID.")
        date.fromisoformat(uploaded)
        query = urlencode({
            "OperationID": operation, "FileUploadedFrom": uploaded + "T00:00:00",
            "FileUploadedTill": uploaded + "T23:59:59.9999999", "Offset": 0, "Limit": 2, "Operator": "And",
        })
        try:
            with closing(HTTPSConnection(HOST, context=self.context, timeout=15)) as connection:
                connection.request("GET", f"/Device/v1/{self.device}/SubmittedFileList?{query}", headers=self.headers)
                with connection.getresponse() as response:
                    if response.status != 200:
                        raise FdmsStatusError("FDMS TEST could not provide this file status.")
                    raw = response.read(LIMIT + 1)
            if len(raw) > LIMIT:
                raise FdmsStatusError("The submitted-file response exceeded the read limit.")
            data = json.loads(raw)
        except (OSError, HTTPException, ValueError, RecursionError):
            raise FdmsStatusError("Could not read a submitted-file response from FDMS TEST.") from None
        if not isinstance(data, dict) or ("rows" in data) == ("fileStatus" in data):
            raise FdmsStatusError("Unexpected submitted-file response.")
        if "rows" in data:
            records, id_field = data["rows"], "operationId"
            if type(data.get("total")) is not int or data["total"] != 1:
                raise FdmsStatusError("The submitted-file query did not identify exactly one result.")
        else:
            records, id_field = data["fileStatus"], "operationID"
        if not isinstance(records, list) or len(records) != 1 or not isinstance(records[0], dict):
            raise FdmsStatusError("Expected one submitted file.")
        row = records[0]
        result_id = row.get(id_field)
        if (type(row.get("deviceId")) is not int or row["deviceId"] != self.device
                or type(result_id) not in (int, str) or str(result_id) != operation):
            raise FdmsStatusError("FDMS TEST did not return the configured device and upload.")
        state = row.get("fileProcessingStatus")
        if not isinstance(state, str) or state not in STATES:
            raise FdmsStatusError("Unknown file processing state.")
        return {"state": STATES[state], "events": []}
