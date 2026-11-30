"""Look up the published planning stage of an Israeli XPLAN record."""
import json
import re
import subprocess
from urllib.parse import urlencode

from adapters.public_cases import EXAMPLE, one_record
from adapters.submission_status import SubmissionStatusError
from public_case_watch import XPLAN_STAGES


LAYER = "https://ags.iplan.gov.il/arcgisiplan/rest/services/PlanningPublic/Xplan/MapServer/1"
NUMBER = re.compile(r"[0-9]{3}-[0-9]{7}")


def query_stage(reference):
    example = reference == EXAMPLE
    fields = "pl_number,internet_short_status"
    query = {"f": "json", "outFields": fields, "returnGeometry": "false"}
    if example:
        query.update(where="internet_short_status = 'התכנית אושרה'",
                     orderByFields="objectid DESC", resultRecordCount=1)
    else:
        query.update(where=f"pl_number = '{reference}'", returnDistinctValues="true",
                     orderByFields=fields, resultRecordCount=2)
    # The government's TLS endpoint interoperates with system curl on Windows.
    # Use the fixed HTTPS layer; discard diagnostic output containing the case number.
    command = ["curl", "-q", "--proto", "=https", "--silent", "--fail", "--max-time", "15",
               "--max-filesize", "65536", LAYER + "/query?" + urlencode(query)]
    try:
        result = subprocess.run(command, check=True, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, timeout=17)
        if len(result.stdout) > 65536:
            raise ValueError
        data = json.loads(result.stdout)
    except (OSError, ValueError, subprocess.SubprocessError):
        raise SubmissionStatusError("Could not read the XPLAN layer using system curl.") from None
    if not isinstance(data, dict) or "error" in data or not example and data.get("exceededTransferLimit"):
        raise SubmissionStatusError("The planning layer did not return a unique record.")
    return one_record(data.get("features")).get("attributes")


class XplanStage:
    def status(self, reference):
        if reference != EXAMPLE and not NUMBER.fullmatch(reference):
            raise ValueError("Use a published plan number with three digits, a hyphen and seven digits.")
        row = query_stage(reference)
        if not isinstance(row, dict):
            raise SubmissionStatusError("Missing XPLAN attributes.")
        number, stage = row.get("pl_number"), row.get("internet_short_status")
        if (not isinstance(number, str) or not NUMBER.fullmatch(number) or not isinstance(stage, str)
                or reference != EXAMPLE and number != reference):
            raise SubmissionStatusError("No matching XPLAN record.")
        stage = " ".join(stage.split())
        if stage not in XPLAN_STAGES or reference == EXAMPLE and stage != "התכנית אושרה":
            raise SubmissionStatusError("Unknown or unexpected published XPLAN stage.")
        return {"state": XPLAN_STAGES[stage], "events": []}
