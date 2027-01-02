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
             "contract": "LotContractsBase", "procedure": "ProceduresBase", "lots": "LotsBase"}


def selector(reference):
    kind, sep, key = reference.partition(":")
    if not sep:
        kind, key = "award", reference
    if kind not in RESOURCES or not (NOTICE_ID.fullmatch(key) or
                                    kind in ("award", "termination") and NOTICE_NUMBER.fullmatch(key)):
        raise ValueError("Use a notice number or record ID, with termination:, contract:, procedure: or lots: as needed.")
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


def decimal_field(amount):
    if (type(amount) not in (int, Decimal) or not Decimal(amount).is_finite()
            or not 0 <= amount < 10**20 or Decimal(amount).as_tuple().exponent < -18):
        raise ValueError("Invalid e-Nabavke decimal.")
    value = format(amount, "f") if amount else "0"
    if "." in value:
        value = value.rstrip("0").rstrip(".")
    return value.replace(".", "_")


def details(row, kind):
    updated = timestamp(row["LastUpdated"])
    if kind == "contract":
        return [timestamp(row["ContractDate"]), updated, record_id(row["ContractingAuthorityId"]),
                record_id(row["SupplierGroupId"]), decimal_field(row["Value"])]
    return [timestamp(row["Announced"]), updated, row["Number"], record_id(row["ProcedureId"])]


def procedure_rows(resource, identifier, fields):
    key = "Id" if resource == RESOURCES["procedure"] else "ProcedureId"
    return matching_rows(resource, key, [identifier], fields)


def matching_rows(resource, key, identifiers, fields):
    query = " or ".join(f"{key} eq {identifier}" for identifier in identifiers)
    params = {"$filter": query, "$select": fields, "$top": 101}
    data = public_json(HOST, "/" + resource + "?" + urlencode(params), parse_float=Decimal,
                       extra_headers={"User-Agent": "GovAPI Core (https://github.com/yellow444/govapi-core)"})
    if not isinstance(data, dict) or "@odata.nextLink" in data or not isinstance(data.get("value"), list):
        raise ValueError("Incomplete e-Nabavke response.")
    rows = data["value"]
    if len(rows) > 100 or any(not isinstance(row, dict) or record_id(row[key]) not in identifiers for row in rows):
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


def lot_codes(lot_ids):
    links = matching_rows("LotCpvCodeLinks", "LotId", lot_ids, "LotId,CpvCodeId,IsMain")
    codes = {identifier: [] for identifier in lot_ids}
    if not links:
        return codes
    ids = sorted({record_id(link["CpvCodeId"]) for link in links})
    rows = matching_rows("CpvCodesBase", "Id", ids, "Id,Code")
    lookup = {record_id(row["Id"]): row["Code"] for row in rows}
    if len(rows) != len(ids) or set(lookup) != set(ids):
        raise ValueError("Missing or duplicate CPV dictionary entries.")
    for link in links:
        code = lookup[record_id(link["CpvCodeId"])]
        if not isinstance(code, str) or not re.fullmatch(r"[0-9]{8}-[0-9]", code) or type(link["IsMain"]) is not bool:
            raise ValueError("Invalid CPV link.")
        codes[record_id(link["LotId"])].append(code + str(int(link["IsMain"])))
    return codes


def lot_criteria(lot_ids):
    rows = matching_rows("LotSubcriterionsBase", "LotId", lot_ids, "Id,LotId,Type,ValueUnitType,Share")
    criteria = {identifier: [] for identifier in lot_ids}
    for row in sorted(rows, key=lambda item: item["Id"]):
        entry = "-".join((record_id(row["Id"]), row["Type"], row["ValueUnitType"], decimal_field(row["Share"])))
        criteria[record_id(row["LotId"])].append(entry)
    return criteria


def lots_status(identifier):
    dates = ("ApplicationDeadlineDateTime", "BidOpeningDateTime", "DocumentationTakeOverDeadlineDate")
    fields = ("Id", "ProcedureId", "No", "Status", "EstimatedValue", "HasComplaint", *dates)
    rows = procedure_rows("LotsBase", identifier, ",".join(fields))
    ids = [record_id(row["Id"]) for row in rows]
    if not ids or len(set(ids)) != len(ids):
        raise ValueError("Missing or duplicate e-Nabavke lots.")
    codes = lot_codes(ids)
    criteria = lot_criteria(ids)
    parts = ["lots", identifier, "v2"]
    for row in sorted(rows, key=lambda item: item["Id"]):
        lot_id = record_id(row["Id"])
        number, amount, complaint = row["No"], row["EstimatedValue"], row["HasComplaint"]
        if type(complaint) is not bool or (number is not None and type(number) is not int):
            raise ValueError("Invalid lot number or complaint flag.")
        value = "_" if amount is None else decimal_field(amount)
        times = [timestamp(row[field]) if row[field] is not None else "_" for field in dates]
        parts.append("~".join([lot_id, "_" if number is None else str(number), row["Status"], value,
                               *times, str(int(complaint)), ",".join(sorted(codes[lot_id])) or "_",
                               ",".join(criteria[lot_id]) or "_"]))
    value = ".".join(parts)
    observation = ba_observation(value)
    return {"state": observation.pop("status"), "events": [], "procurement": value, **observation}


class BosnianAwardNotice:
    def status(self, reference, *, watch=False):
        example = reference == EXAMPLE
        kind, key = ("award", None) if example else selector(reference)
        if kind in ("procedure", "lots"):
            try:
                return lots_status(key) if kind == "lots" else procedure_status(key)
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
