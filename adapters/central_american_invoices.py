"""Read one Salvadoran DTE reception or Guatemalan certifier record in TEST."""

import json
import re
from urllib.parse import urlencode
from uuid import UUID

from adapters.lusophone_fiscal import read_json
from adapters.submission_status import SubmissionStatusError, bearer_token, get_json


def document_uuid(value):
    identifier = UUID(value)
    if identifier.int == 0 or str(identifier) != value.lower():
        raise ValueError("Configure a canonical document UUID.")
    return identifier


class SalvadoranDteTest:
    def __init__(self, token, issuer):
        self.token = bearer_token(token)
        if not re.fullmatch(r"(?:[0-9]{9}|[0-9]{14})", issuer):
            raise ValueError("Configure the issuer's NIT without hyphens.")
        self.issuer = issuer

    def status(self, reference):
        if document_uuid(reference).version != 4:
            raise ValueError("Use the generation UUID of an existing TEST factura.")
        code = reference.upper()
        lookup = {"nitEmisor": self.issuer, "tdte": "01", "codigoGeneracion": code}
        result = read_json("apitest.dtes.mh.gob.sv", "POST", "/fesv/recepcion/consultadte", {
            "Authorization": f"Bearer {self.token}", "Content-Type": "application/json", "User-Agent": "GovAPI-Core",
        }, json.dumps(lookup).encode("utf-8"))
        received = result.get("codigoGeneracion")
        seal = result.get("selloRecibido")
        if (result.get("ambiente") != "00" or not isinstance(received, str) or received.upper() != code
                or result.get("estado") != "PROCESADO" or not isinstance(seal, str) or not seal.strip()):
            raise SubmissionStatusError("The TEST service did not confirm receipt of the configured DTE.")
        return {"state": "DTE received and processed", "events": []}


class GuatemalanDigifactTest:
    def __init__(self, token, issuer, username):
        if (not re.fullmatch(r"[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+", token)
                or not re.fullmatch(r"[0-9]{11}[0-9K]", issuer)
                or not 1 <= len(username) <= 120 or not username.isprintable()):
            raise ValueError("Configure the certifier TEST token, padded issuer NIT and operator username.")
        self.token, self.issuer, self.username = token, issuer, username

    def status(self, reference):
        code = str(document_uuid(reference)).upper()
        query = urlencode({"COUNTRY": "GT", "TAXID": self.issuer, "DATA1": "SHARED_GETDTEINFO",
                           "DATA2": "AUTHNUMBER|" + code, "USERNAME": self.username})
        result = get_json("testnucgt.digifact.com", "/api/Shared?" + query, api_key=self.token,
                          api_key_header="Authorization", body_limit=4 * 1024 * 1024)
        outcome, rows = result.get("REQUEST_DATA"), result.get("RESPONSE")
        if (not isinstance(outcome, list) or len(outcome) != 1 or not isinstance(outcome[0], dict)
                or outcome[0].get("Codigo") != "1" or not isinstance(rows, list) or len(rows) != 1
                or not isinstance(rows[0], dict)):
            raise SubmissionStatusError("Expected one successful certified DTE lookup.")
        row = rows[0]
        if (row.get("TIPO_DTE") != "FACT" or not isinstance(row.get("GUID"), str) or row["GUID"].upper() != code
                or any(not isinstance(row.get(key), str) or not row[key].strip() for key in ("SERIE", "NUMERO"))):
            raise SubmissionStatusError("The certifier did not return the configured invoice.")
        return {"state": "Certified invoice retrieved", "events": []}
