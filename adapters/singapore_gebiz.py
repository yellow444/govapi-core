"""Read public GeBIZ results by tender, agency or supplier."""

from contextlib import closing
from hashlib import sha256
from datetime import datetime, timezone
from http.client import HTTPException, HTTPSConnection
import json
from urllib.parse import urlencode

from public_case_watch import gebiz_amount


DATASET_ID = "d_acde1106003906a75c3fa052592f2fcb"
DATASET_URL = f"https://data.gov.sg/datasets/{DATASET_ID}/view"
LICENSE_URL = "https://developers.data.gov.sg/open-data-licence"
SOURCE = "Ministry of Finance · Government Procurement via GeBIZ"
KIND = "GeBIZ published tender result"
FIELDS = ("tender_no", "agency", "award_date", "tender_detail_status", "awarded_amt",
          "supplier_name", "tender_description")
RESULT_LIMIT = 100
BODY_LIMIT = 256 * 1024


class GebizReadError(Exception):
    """The public dataset did not return a complete, matching tender result."""


def _read_json(host, path, *, connect_timeout, read_timeout):
    try:
        with closing(HTTPSConnection(host, timeout=connect_timeout)) as connection:
            connection.request("GET", path, headers={"Accept": "application/json", "User-Agent": "GovAPI-Core/0.1"})
            if connection.sock is not None:
                connection.sock.settimeout(read_timeout)
            with connection.getresponse() as response:
                if response.status != 200:
                    raise GebizReadError(f"data.gov.sg returned HTTP {response.status}.")
                raw = response.read(BODY_LIMIT + 1)
        if len(raw) > BODY_LIMIT:
            raise GebizReadError("data.gov.sg returned a response above the read limit.")
        payload = json.loads(raw)
    except GebizReadError:
        raise
    except (HTTPException, OSError, ValueError, RecursionError):
        raise GebizReadError("Could not read the public GeBIZ dataset.") from None
    if not isinstance(payload, dict):
        raise GebizReadError("data.gov.sg returned an unexpected response.")
    return payload


def validate_tender_number(value):
    if (not isinstance(value, str) or not 1 <= len(value) <= 120 or value != value.strip()
            or not value.isprintable()):
        raise ValueError("Configure the exact GeBIZ tender number under a local alias.")
    return value


def binding(tender_no):
    return sha256(f"sg|gebiz|{validate_tender_number(tender_no)}".encode()).hexdigest()


def selector(reference):
    reference = validate_tender_number(reference)
    prefix, _, name = reference.partition(":")
    if prefix in ("agency", "supplier"):
        name = validate_tender_number(name)
        if prefix == "agency" and name == "ACRA":
            name = "Accounting And Corporate Regulatory Authority"
        return ("agency" if prefix == "agency" else "supplier_name"), name
    return "tender_no", reference


def search_path(tender_no):
    field, value = selector(tender_no)
    params = {
        "resource_id": DATASET_ID,
        "filters": json.dumps({field: value}, ensure_ascii=False, separators=(",", ":")),
        "fields": ",".join(FIELDS) + (",_id" if field != "tender_no" else ""),
        "limit": str(RESULT_LIMIT),
    }
    return "/api/action/datastore_search?" + urlencode(params)


def dataset_updated_at(payload):
    if not isinstance(payload, dict) or payload.get("code") != 1:
        return None
    data = payload.get("data")
    if not isinstance(data, dict):
        return None
    dataset_id = data.get("datasetId")
    if dataset_id != DATASET_ID:
        raise GebizReadError("The dataset metadata belongs to a different catalogue entry.")
    value = data.get("lastUpdatedAt")
    if not isinstance(value, str) or not value or len(value) > 40:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return value if parsed.tzinfo is not None else None


def _optional_dataset_metadata():
    try:
        return _read_json("api-production.data.gov.sg", f"/v2/public/api/datasets/{DATASET_ID}/metadata",
                          connect_timeout=2, read_timeout=2)
    except GebizReadError:
        return None


def _clean_cell(row, key):
    if key not in row:
        raise GebizReadError("The result row is missing a requested GeBIZ field.")
    value = row[key]
    if value is None or value == "":
        return None
    if not isinstance(value, str) or len(value) > 500 or not value.isprintable():
        raise GebizReadError("The result row contains an invalid GeBIZ field.")
    return value


def read_result_rows(payload, tender_no):
    if not isinstance(payload, dict) or payload.get("success") is not True:
        raise GebizReadError("The GeBIZ dataset search did not succeed.")
    result = payload.get("result")
    if not isinstance(result, dict):
        raise GebizReadError("The GeBIZ dataset search returned no result table.")
    result_dataset_id = result.get("resource_id")
    if result_dataset_id != DATASET_ID:
        raise GebizReadError("The dataset response belongs to a different catalogue entry.")
    advertised_limit = result.get("limit", RESULT_LIMIT)
    if type(advertised_limit) is not int or advertised_limit < 1:
        raise GebizReadError("The GeBIZ dataset search returned an invalid page limit.")
    effective_limit = min(RESULT_LIMIT, advertised_limit)
    records = result.get("records")
    if not isinstance(records, list) or any(not isinstance(row, dict) for row in records):
        raise GebizReadError("The GeBIZ dataset search returned an invalid row list.")
    if len(records) > RESULT_LIMIT:
        raise GebizReadError("The GeBIZ dataset search exceeded the 100-row read limit.")
    total = result.get("total")
    if total is not None and (type(total) is not int or total < len(records)):
        raise GebizReadError("The GeBIZ dataset search returned an invalid total row count.")
    if total is not None and total > len(records):
        raise GebizReadError("More matching GeBIZ rows exist than were returned; no partial result was shown.")
    if total is None and len(records) >= effective_limit:
        raise GebizReadError("The GeBIZ result reached its page limit without a total count; no partial result was shown.")

    field, value = selector(tender_no)
    ids = set()
    rows = []
    for row in records:
        returned_tender_no = _clean_cell(row, "tender_no")
        if not returned_tender_no or _clean_cell(row, field) != value:
            raise GebizReadError("The dataset returned a row outside the requested GeBIZ filter.")
        try:
            amount = gebiz_amount(row["awarded_amt"])
        except (KeyError, ValueError) as exc:
            raise GebizReadError("Missing or invalid GeBIZ award amount.") from exc
        rows.append({
            "awarded_amt": amount,
            "currency": "SGD",
            "agency": _clean_cell(row, "agency"),
            "award_date": _clean_cell(row, "award_date"),
            "tender_detail_status": _clean_cell(row, "tender_detail_status"),
            "supplier_name": _clean_cell(row, "supplier_name"),
            "tender_description": _clean_cell(row, "tender_description"),
        })
        if field != "tender_no":
            row_id = row.get("_id")
            if type(row_id) is not int or row_id < 1 or row_id in ids:
                raise GebizReadError("Missing or repeated GeBIZ row identifier.")
            ids.add(row_id)
            rows[-1].update(tender_no=returned_tender_no, row_id=str(row_id))
    if field != "tender_no":
        return sorted(rows, key=lambda row: (row["tender_no"], row["row_id"]))
    return sorted(rows, key=lambda row: tuple(row[key] or "" for key in FIELDS[1:]))


def result_summary(rows):
    if not rows:
        return "No matching row in this dataset"
    row_word = "row" if len(rows) == 1 else "rows"
    labels = sorted({row["tender_detail_status"] for row in rows if row["tender_detail_status"]})
    missing = sum(not row["tender_detail_status"] for row in rows)
    if len(labels) == 1 and not missing:
        return labels[0]
    if labels and missing:
        return f"{len(rows)} matching {row_word}; source result labels incomplete ({missing} missing)"
    if labels:
        return f"{len(rows)} matching rows with {len(labels)} source result labels"
    return f"{len(rows)} matching {row_word}; source result label unavailable"


class SingaporeGebiz:
    def status(self, tender_no):
        tender_no = validate_tender_number(tender_no)
        payload = _read_json("data.gov.sg", search_path(tender_no), connect_timeout=3, read_timeout=7)
        rows = read_result_rows(payload, tender_no)

        updated_at = None
        try:
            updated_at = dataset_updated_at(_optional_dataset_metadata())
        except GebizReadError:
            # A mismatched metadata entry cannot alter the accepted rows, but freshness stays unknown.
            updated_at = None
        read_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        attribution = (
            f"Contains information from {SOURCE}, accessed on {read_at[:10]} from {DATASET_URL}, "
            f"made available under the Singapore Open Data Licence version 1.0 ({LICENSE_URL})."
        )
        field, value = selector(tender_no)
        return {
            "state": result_summary(rows),
            "events": [],
            "environment": "public",
            "retrieval": "live",
            **({"filter": {field: value},
                "tender_count": len({row["tender_no"] for row in rows})}
               if field != "tender_no" else {"tender_no": tender_no}),
            "record_count": len(rows),
            "results": rows,
            "source": SOURCE,
            "source_url": DATASET_URL,
            "licence_url": LICENSE_URL,
            "dataset_updated_at": updated_at,
            "dataset_freshness": (f"Dataset last updated {updated_at}" if updated_at
                                  else "Dataset refresh time unavailable"),
            "read_at": read_at,
            "attribution": attribution,
        }
