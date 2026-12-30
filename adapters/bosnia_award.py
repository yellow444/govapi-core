"""Read a public e-Nabavke procedure, notice or lot contract."""

from datetime import datetime, timezone
from decimal import Decimal
from hashlib import sha256
import re
from urllib.parse import urlencode

from adapters.public_cases import EXAMPLE, one_record, public_json
from adapters.submission_status import SubmissionStatusError
from public_case_watch import ba_observation


HOST = "open.ejn.gov.ba"
NOTICE_ID = re.compile(r"[1-9][0-9]{0,9}")
NOTICE_NUMBER = re.compile(r"[0-9]{1,10}(?:-[0-9]{1,10}){2,7}/[0-9]{2,4}")
RESOURCES = {"award": "AwardNoticesBase", "termination": "TerminationNoticesBase",
             "contract": "LotContractsBase", "procedure": "ProceduresBase"}


def selector(reference):
    kind, sep, key = reference.partition(":")
    if not sep:
        kind, key = "award", reference
    if kind not in RESOURCES or not (NOTICE_ID.fullmatch(key) or
                                    kind in ("award", "termination") and NOTICE_NUMBER.fullmatch(key)):
        raise ValueError("Use a notice number or record ID, with termination:, contract: or procedure: as needed.")
    return kind, key


def binding(reference):
    kind, key = selector(reference)
    if not NOTICE_ID.fullmatch(key):
        raise ValueError("Use a fixed e-Nabavke record ID for Bell.")
    return sha256(f"ba|{kind}|{key}".encode()).hexdigest()


def timestamp(value):
    match = re.fullmatch(r"([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2})"
                         r"(?:\.([0-9]{1,7}))?(Z|[+-][0-9]{2}:[0-9]{2})", value)
    if not match:
        raise ValueError("Invalid e-Nabavke timestamp.")
    utc = datetime.fromisoformat(match[1] + match[3]).astimezone(timezone.utc)
    return utc.strftime("%Y%m%dT%H%M%S") + (match[2] or "").ljust(7, "0") + "Z"


def record_id(value):
    if type(value) is not int or not NOTICE_ID.fullmatch(str(value)):
        raise ValueError("Invalid e-Nabavke ID.")
    return str(value)


def details(row, kind):
    updated = timestamp(row["LastUpdated"])
    if kind == "contract":
        amount = row["Value"]
        if type(amount) not in (int, Decimal) or not Decimal(amount).is_finite():
            raise ValueError("Invalid contract amount.")
        if not 0 <= amount < 10**20 or Decimal(amount).as_tuple().exponent < -18:
            raise ValueError("Invalid contract amount.")
        value = format(amount, "f")
        if "." in value:
            value = value.rstrip("0").rstrip(".")
        return [timestamp(row["ContractDate"]), updated, record_id(row["ContractingAuthorityId"]),
                record_id(row["SupplierGroupId"]), value.replace(".", "_")]
    return [timestamp(row["Announced"]), updated, row["Number"], record_id(row["ProcedureId"])]


def procedure_rows(resource, identifier, fields):
    key = "Id" if resource == RESOURCES["procedure"] else "ProcedureId"
    params = {"$filter": f"{key} eq {identifier}", "$select": fields, "$top": 101}
    data = public_json(HOST, "/" + resource + "?" + urlencode(params),
                       extra_headers={"User-Agent": "GovAPI Core (https://github.com/yellow444/govapi-core)"})
    if not isinstance(data, dict) or "@odata.nextLink" in data or not isinstance(data.get("value"), list):
        raise ValueError("Incomplete e-Nabavke response.")
    rows = data["value"]
    if len(rows) > 100 or any(not isinstance(row, dict) or record_id(row[key]) != identifier for row in rows):
        raise ValueError("Invalid or unmatched e-Nabavke procedure records.")
    return rows


def procedure_status(identifier):
    procedure = one_record(procedure_rows(RESOURCES["procedure"], identifier, "Id,Status,LastUpdated"))
    notice = one_record(procedure_rows("ProcurementNoticesBase", identifier,
                                       "Id,ProcedureId,ApplicationDeadlineDateTime,BidOpeningDateTime"))
    parts = ["procedure", identifier, procedure["Status"], timestamp(procedure["LastUpdated"]), record_id(notice["Id"])]
    for field in ("ApplicationDeadlineDateTime", "BidOpeningDateTime"):
        parts.append(timestamp(notice[field]) if notice[field] is not None else "_")
    for kind in ("award", "termination"):
        rows = procedure_rows(RESOURCES[kind], identifier, "Id,ProcedureId,Number,Announced,LastUpdated")
        for row in sorted(rows, key=lambda item: item["Id"]):
            announced, updated, number, _ = details(row, kind)
            parts.extend((kind, record_id(row["Id"]), number, announced, updated))
    value = ".".join(parts)
    observation = ba_observation(value)
    return {"state": observation.pop("status"), "events": [], "procurement": value, **observation}


class BosnianAwardNotice:
    def status(self, reference, *, watch=False):
        example = reference == EXAMPLE
        kind, key = ("award", None) if example else selector(reference)
        if kind == "procedure":
            try:
                return procedure_status(key)
            except (KeyError, TypeError, ValueError, OverflowError):
                raise SubmissionStatusError("Invalid or unmatched e-Nabavke procedure.") from None
        params = {}
        if example:
            params.update({"$filter": "Announced ne null", "$orderby": "Id desc", "$top": 1})
        elif NOTICE_ID.fullmatch(key):
            params["$filter"] = f"Id eq {key}"
        else:
            params["$filter"] = f"Number eq '{key}'"
        params.setdefault("$top", 2)
        data = public_json(HOST, "/" + RESOURCES[kind] + "?" + urlencode(params), parse_float=Decimal,
                           extra_headers={"User-Agent": "GovAPI Core (https://github.com/yellow444/govapi-core)"})
        if not isinstance(data, dict) or data.get("@odata.nextLink"):
            raise SubmissionStatusError("Expected one page of e-Nabavke records.")
        row = one_record(data.get("value"))
        try:
            identifier = record_id(row["Id"])
            if not example and key != (identifier if key.isdecimal() else row["Number"]):
                raise ValueError("The record does not match the reference.")
            if kind == "award" and not watch:
                number = row["Number"]
                if not isinstance(number, str) or not number.strip():
                    raise ValueError("Missing award notice number.")
                if not NOTICE_NUMBER.fullmatch(number) or not row.get("LastUpdated") or not row.get("ProcedureId"):
                    published = datetime.fromisoformat(row["Announced"])
                    if published.utcoffset() is None:
                        raise ValueError("Missing publication timezone.")
                    return {"state": "Award notice published", "events": [],
                            "publication_date": published.astimezone(timezone.utc).date().isoformat()}
            value = ".".join([kind, identifier, *details(row, kind)])
            observation = ba_observation(value)
        except (KeyError, TypeError, ValueError, OverflowError):
            raise SubmissionStatusError("Invalid or unmatched e-Nabavke record.") from None
        result = {"state": observation.pop("status"), "events": [], "procurement": value, **observation}
        if kind != "contract":
            result["publication_date"] = result["announced"][:10]
        return result
