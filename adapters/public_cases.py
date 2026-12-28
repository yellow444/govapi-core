"""Read public parliamentary cases, planning applications and regional consents."""

from contextlib import closing
from http.client import HTTPException, HTTPSConnection
import json
import re
from urllib.parse import urlencode
from uuid import UUID

from adapters.submission_status import SubmissionStatusError


EXAMPLE_ALIAS = "public-example"
EXAMPLE = "@current-public-example"
PHASES = {"edit": "Draft discussion", "sign": "Collecting signatures", "parliament": "In parliament",
          "government": "With government", "done": "Concluded"}


class PublicCaseError(SubmissionStatusError):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status = status
        self.code = code


def public_json(host, path, accept="application/json", *, extra_headers=None, parse_float=None):
    limit = 256 * 1024
    try:
        with closing(HTTPSConnection(host, timeout=15)) as connection:
            connection.request("GET", path, headers={"Accept": accept, **(extra_headers or {})})
            with connection.getresponse() as response:
                if response.status != 200:
                    status, code = {
                        401: (403, "access_denied"), 403: (403, "access_denied"),
                        404: (404, "record_not_found"), 429: (429, "rate_limited"),
                    }.get(response.status, (503, "upstream_unavailable") if response.status >= 500
                          else (502, "upstream_invalid_response"))
                    raise PublicCaseError(status, code, "The public record is unavailable.")
                raw = response.read(limit + 1)
        if len(raw) > limit:
            raise PublicCaseError(502, "upstream_invalid_response", "The public result exceeds the size limit.")
        return json.loads(raw, parse_float=parse_float)
    except (HTTPException, OSError):
        raise PublicCaseError(503, "upstream_unavailable", "The public service returned no readable record.") from None
    except ValueError:
        raise PublicCaseError(502, "upstream_invalid_response", "The public service returned no readable record.") from None


def one_record(rows):
    if not isinstance(rows, list) or len(rows) != 1 or not isinstance(rows[0], dict):
        raise SubmissionStatusError("Expected one public record.")
    return rows[0]


class EstonianInitiative:
    def status(self, reference):
        example = reference == EXAMPLE
        if not example and str(UUID(reference)) != reference.lower():
            raise ValueError("Use the public initiative UUID.")
        route = "?for=parliament&limit=1" if example else "/" + reference.lower()
        payload = public_json("rahvaalgatus.ee", "/initiatives" + route,
                              "application/vnd.rahvaalgatus.initiative+json; v=1")
        row = one_record(payload) if example else payload
        if (not isinstance(row, dict) or not isinstance(row.get("id"), str)
                or not example and row["id"].lower() != reference.lower()
                or example and row.get("for") != "parliament"
                or row.get("phase") not in PHASES):
            raise SubmissionStatusError("Unknown or mismatched public initiative.")
        return {"state": PHASES[row["phase"]], "events": []}


class DanishResolution:
    def status(self, reference):
        example = reference == EXAMPLE
        if not example and not re.fullmatch(r"[1-9][0-9]{0,9}", reference):
            raise ValueError("Use the integer case ID from Folketinget.")
        fields = {"$select": "id,Sagstype/type,Sagsstatus/status", "$expand": "Sagstype,Sagsstatus"}
        if example:
            fields.update({"$filter": "Sagstype/type eq 'beslutningsforslag'", "$orderby": "id desc", "$top": "1"})
        path = "/api/Sag" + ("" if example else f"({reference})")
        payload = public_json("oda.ft.dk", path + "?" + urlencode(fields))
        if not isinstance(payload, dict):
            raise SubmissionStatusError("Unknown parliamentary case response.")
        row = one_record(payload.get("value")) if example else payload
        kind, status = row.get("Sagstype"), row.get("Sagsstatus")
        if (type(row.get("id")) is not int or not example and str(row["id"]) != reference
                or not isinstance(kind, dict) or kind.get("type") != "Beslutningsforslag"
                or not isinstance(status, dict) or not isinstance(status.get("status"), str)
                or not re.fullmatch(r"[\w .,/()-]{1,80}", status["status"])):
            raise SubmissionStatusError("Expected a resolution proposal with its published status.")
        return {"state": status["status"], "events": []}


def arcgis_record(host, layer, fields, where, example_order=None):
    query = {"f": "json", "where": where, "outFields": fields, "returnGeometry": "false",
             "resultRecordCount": 1 if example_order else 2}
    if example_order:
        query["orderByFields"] = example_order
    else:
        # Several locations can represent one record. Conflicting states must stay distinct.
        query.update(returnDistinctValues="true", orderByFields=fields)
    data = public_json(host, layer + "/query?" + urlencode(query))
    if (not isinstance(data, dict) or "error" in data
            or not example_order and data.get("exceededTransferLimit")):
        raise SubmissionStatusError("The public layer did not return a unique case.")
    rows = data.get("features")
    if rows == []:
        raise PublicCaseError(404, "record_not_found", "Expected one public record.")
    if isinstance(rows, list) and len(rows) > 1:
        raise PublicCaseError(409, "ambiguous_match", "Expected one public record.")
    attributes = one_record(rows).get("attributes")
    if not isinstance(attributes, dict):
        raise SubmissionStatusError("Missing case attributes in the public layer.")
    return attributes


class NswDevelopmentApplication:
    states = {
        "Additional Information Requested", "Cancelled", "Deferred Commencement", "Determined", "In Progress",
        "On Exhibition", "Open", "Operational consent declined", "Operational consent issued",
        "Operational consent requested", "Pending Court Appeal", "Pending Lodgement", "Refused", "Rejected",
        "Returned", "Under Assessment", "Withdrawn",
    }
    decisions = {"Approved", "Deferred Commencement Consent", "Refused"}

    def status(self, reference):
        example = reference == EXAMPLE
        if not example and not re.fullmatch(r"PAN-[0-9]{1,16}", reference):
            raise ValueError("Use an NSW Planning Portal application number.")
        base = "APPLICATION_TYPE = 'Development Application'"
        fields = "PLANNING_PORTAL_APP_NUMBER,APPLICATION_TYPE,STATUS,ASSESMENT_RESULT"
        if example:
            fields += ",COUNCIL_NAME"
            where = (base + " AND COUNCIL_NAME = 'Council of the City of Sydney'"
                     " AND PLANNING_PORTAL_APP_NUMBER LIKE 'PAN-%' AND STATUS IS NOT NULL")
        else:
            where = base + f" AND PLANNING_PORTAL_APP_NUMBER = '{reference}'"
        row = arcgis_record("mapprod3.environment.nsw.gov.au",
                            "/arcgis/rest/services/Planning/Planning_Portal_Application_Tracking/MapServer/0",
                            fields, where, "LAST_UPDATED_DATE DESC,OBJECTID DESC" if example else None)
        number, state = row.get("PLANNING_PORTAL_APP_NUMBER"), row.get("STATUS")
        if number and (example or number == reference) and row.get("APPLICATION_TYPE") == "Development Application" and state in (None, ""):
            raise PublicCaseError(422, "status_unavailable", "The exact record has no status.")
        if (row.get("APPLICATION_TYPE") != "Development Application" or not isinstance(number, str)
                or not re.fullmatch(r"PAN-[0-9]{1,16}", number) or not example and number != reference
                or example and row.get("COUNCIL_NAME") != "Council of the City of Sydney"
                or not isinstance(state, str) or state not in self.states):
            raise SubmissionStatusError("Unknown or mismatched NSW development application.")
        decision = row.get("ASSESMENT_RESULT")
        if state == "Determined" and isinstance(decision, str) and decision in self.decisions:
            state = f"{state} ({decision})"
        return {"state": state, "events": []}


class CanterburyResourceConsent:
    states = {
        "Application Reassigned EPA", "Application Suspended", "Application Waiting s88", "Application at Hearing",
        "Application in Process", "Application on Hold", "Awaiting assessment", "Issued - Active",
        "Issued - Inactive", "Issued - s124 Continuance", "Obj or Appeal in Process",
    }

    def status(self, reference):
        example = reference == EXAMPLE
        if not example and not re.fullmatch(r"CRC[0-9]{6}", reference):
            raise ValueError("Use the public Canterbury CRC consent number.")
        fields = "ConsentNo,ConsentStatus"
        if example:
            fields += ",GIS_TerritorialAuthority"
            where = ("ConsentNo LIKE 'CRC______' AND ConsentStatus IS NOT NULL"
                     " AND GIS_TerritorialAuthority LIKE '%Christchurch%'")
        else:
            where = f"ConsentNo = '{reference}'"
        row = arcgis_record("gis.ecan.govt.nz", "/arcgis/rest/services/Public/Resource_Consents_Active/MapServer/45",
                            fields, where, "ConsentNo DESC,OBJECTID DESC" if example else None)
        number, state = row.get("ConsentNo"), row.get("ConsentStatus")
        territory = row.get("GIS_TerritorialAuthority")
        if number and (example or number == reference) and state in (None, ""):
            raise PublicCaseError(422, "status_unavailable", "The exact record has no status.")
        if (not isinstance(number, str) or not re.fullmatch(r"CRC[0-9]{6}", number)
                or not example and number != reference or not isinstance(state, str) or state not in self.states
                or example and (not isinstance(territory, str) or "Christchurch" not in territory)):
            raise SubmissionStatusError("Unknown or mismatched Canterbury resource consent.")
        return {"state": state, "events": []}
