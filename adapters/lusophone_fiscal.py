"""Read a Cabo Verde TEST fiscal document or an Angola homologation filing batch."""

import base64
from contextlib import closing
from datetime import date, datetime, timezone
from http.client import HTTPException, HTTPSConnection
import json
from pathlib import Path
import re
from uuid import uuid4

from adapters.submission_status import SubmissionStatusError, bearer_token


def read_json(host, method, path, headers, body=None):
    limit = 4 * 1024 * 1024
    try:
        with closing(HTTPSConnection(host, timeout=15)) as connection:
            connection.request(method, path, body=body, headers={"Accept": "application/json", **headers})
            with connection.getresponse() as response:
                if response.status != 200:
                    raise SubmissionStatusError("The tax service did not return a status.")
                raw = response.read(limit + 1)
        if len(raw) > limit:
            raise SubmissionStatusError("The status response exceeded the read limit.")
        data = json.loads(raw)
    except (OSError, HTTPException, ValueError, RecursionError):
        raise SubmissionStatusError("Could not read a tax service response.") from None
    if not isinstance(data, dict):
        raise SubmissionStatusError("Expected a tax service status object.")
    return data


class CaboVerdeDfeTest:
    def __init__(self, token):
        self.token = bearer_token(token)

    def status(self, reference):
        if not re.fullmatch(r"CV3[0-9]{42}", reference):
            raise ValueError("Use an existing IUD from the TEST repository.")
        result = read_json("services.efatura.cv", "GET", f"/v1/dfe/{reference}", {
            "Authorization": f"Bearer {self.token}", "cv-ef-repository-code": "3",
        })
        dfe = result.get("payload")
        if (result.get("succeeded") is not True or not isinstance(dfe, dict)
                or dfe.get("Id") != reference or type(dfe.get("RepositoryCode")) is not int
                or dfe["RepositoryCode"] != 3):
            raise SubmissionStatusError("The response did not identify the configured TEST document.")
        for field, state in (("CanceledDateTime", "Cancellation recorded"),
                             ("AuthorizedDateTime", "Authorization recorded")):
            value = dfe.get(field)
            if value is None:
                if field == "CanceledDateTime" and dfe.get("CanceledByDfeId"):
                    raise SubmissionStatusError("Incomplete cancellation metadata.")
                continue
            if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}(?:T.+)?", value):
                raise SubmissionStatusError("Invalid fiscal document date.")
            try:
                if "T" in value:
                    datetime.fromisoformat(value)
                else:
                    date.fromisoformat(value)
            except ValueError:
                raise SubmissionStatusError("Invalid fiscal document date.") from None
            return {"state": state, "events": []}
        return {"state": "Document retrieved", "events": []}


ANGOLA_RESULTS = {
    "0": "Completed with no invalid invoices", "1": "Completed with valid and invalid invoices",
    "2": "Completed with no valid invoices", "8": "Processing", "9": "Processing canceled",
}


def signed_fields(token, names):
    """Read the exact claims prepared by the operator. AGT verifies both signatures."""
    if (not isinstance(token, str) or len(token) > 16384
            or not re.fullmatch(r"[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+", token)):
        raise ValueError("Expected a compact RS256 JWS.")
    header, payload, _ = token.split(".")
    decode = base64.urlsafe_b64decode
    metadata = json.loads(decode(header + "=" * (-len(header) % 4)))
    fields = json.loads(decode(payload + "=" * (-len(payload) % 4)))
    if (not isinstance(metadata, dict) or metadata.get("alg") != "RS256"
            or not isinstance(fields, dict) or fields.keys() != names
            or any(not isinstance(v, str) or not v or not v.isprintable() for v in fields.values())):
        raise ValueError("Unexpected AGT signature payload.")
    return fields


class AngolanFilingHomologation:
    def __init__(self, username, password, profile_path):
        if ":" in username:
            raise ValueError("Invalid Basic Auth username.")
        self.auth = base64.b64encode(f"{username}:{password}".encode()).decode("ascii")
        path = Path(profile_path).resolve()
        if path.is_relative_to(Path(__file__).resolve().parents[1]):
            raise ValueError("Keep the signed lookup profile outside the checkout.")
        try:
            with path.open("rb") as stream:
                raw = stream.read(1024 * 1024 + 1)
            if len(raw) > 1024 * 1024:
                raise ValueError("Oversized signature profile.")
            profile = json.loads(raw)
            token = profile["softwareSignature"]
            detail = signed_fields(token, {"productId", "productVersion", "softwareValidationNumber"})
            self.software = {"softwareInfoDetail": detail, "jwsSoftwareSignature": token}
            self.taxpayer = profile["taxRegistrationNumber"]
            self.signatures = {}
            if not isinstance(self.taxpayer, str) or not 1 <= len(self.taxpayer) <= 15 or not self.taxpayer.isprintable():
                raise ValueError("Invalid taxpayer identifier.")
            if not isinstance(profile["lookupSignatures"], list) or not profile["lookupSignatures"]:
                raise ValueError("Provide an issuer signature for each configured lookup.")
            for token in profile["lookupSignatures"]:
                lookup = signed_fields(token, {"taxRegistrationNumber", "requestID"})
                request_id = lookup["requestID"]
                if (lookup["taxRegistrationNumber"] != self.taxpayer or len(request_id) > 15
                        or request_id in self.signatures):
                    raise ValueError("Invalid or duplicate signed lookup.")
                self.signatures[request_id] = token
        except (KeyError, TypeError, ValueError, OSError, RecursionError):
            raise ValueError("Could not load the AGT signed lookup profile.") from None

    def status(self, reference):
        if reference not in self.signatures:
            raise ValueError("Provide the issuer signature for this existing homologation request.")
        payload = {
            "schemaVersion": "2.0", "submissionUUID": str(uuid4()),
            "submissionTimeStamp": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
            "taxRegistrationNumber": self.taxpayer, "requestID": reference, "softwareInfo": self.software,
            "jwsSignature": self.signatures[reference],
        }
        result = read_json("sifphml.minfin.gov.ao", "POST", "/sigt/fe/v1/obterEstado", {
            "Authorization": f"Basic {self.auth}", "Content-Type": "application/json",
        }, json.dumps(payload).encode("utf-8"))
        if (result.get("requestID") != reference or result.get("taxRegistrationNumber") not in (None, self.taxpayer)):
            raise SubmissionStatusError("AGT did not return the requested filing batch.")
        code = result.get("resultCode")
        if type(code) not in (int, str) or str(code) not in ANGOLA_RESULTS:
            raise SubmissionStatusError("AGT did not return a processing state.")
        return {"state": ANGOLA_RESULTS[str(code)], "events": []}
