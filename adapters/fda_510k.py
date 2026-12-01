"""Read one exact FDA 510(k) decision from the public openFDA dataset."""

from contextlib import closing
from datetime import datetime, timezone
from http.client import HTTPException, HTTPSConnection
import json
import re
from urllib.parse import urlencode


HOST = "api.fda.gov"
ENDPOINT = "/device/510k.json"
SOURCE = "U.S. Food and Drug Administration · openFDA 510(k) Clearances"
SOURCE_URL = "https://www.fda.gov/medical-devices/510k-clearances/search-releasable-510k-database"
API_URL = "https://open.fda.gov/apis/device/510k/"
LICENSE_URL = "https://open.fda.gov/terms/"
K_NUMBER = re.compile(r"K[0-9]{6}")
REFERENCE = re.compile(r"fda510k:(K[0-9]{6})")
DATE = re.compile(r"(?:[0-9]{8}|[0-9]{4}-[0-9]{2}-[0-9]{2})")
UPDATED = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
BODY_LIMIT = 256 * 1024
KIND = "FDA 510(k) published decision"
DECISIONS = {
    "SEKD": "Substantially Equivalent - Kit with Drugs",
    "SESD": "Substantially Equivalent with Drug",
    "SESE": "Substantially Equivalent",
    "SESK": "Substantially Equivalent - Kit",
    "SESP": "Substantially Equivalent - Postmarket Surveillance Required",
    "SESU": "Substantially Equivalent - With Limitations",
    "SESR": "Potential Recall",
}


class Fda510kError(Exception):
    """The public FDA dataset did not return one complete matching decision."""


def parse_reference(reference):
    if not isinstance(reference, str) or not (match := REFERENCE.fullmatch(reference)):
        raise ValueError("Use an FDA reference in the form fda510k:K123456.")
    return match.group(1)


def search_path(k_number):
    if not isinstance(k_number, str) or not K_NUMBER.fullmatch(k_number):
        raise ValueError("Use an FDA K-number with six digits.")
    query = urlencode({"search": f'k_number:"{k_number}"', "limit": "2"})
    return f"{ENDPOINT}?{query}"


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON field")
        result[key] = value
    return result


def _read_json(k_number):
    path = search_path(k_number)
    try:
        with closing(HTTPSConnection(HOST, timeout=4)) as connection:
            connection.request("GET", path, headers={"Accept": "application/json", "User-Agent": "GovAPI-Core/0.1"})
            if connection.sock is not None:
                connection.sock.settimeout(8)
            with connection.getresponse() as response:
                status = response.status
                if status not in (200, 404) or response.headers.get_content_type() != "application/json":
                    raise Fda510kError(f"openFDA returned HTTP {status}.")
                raw = response.read(BODY_LIMIT + 1)
        if len(raw) > BODY_LIMIT:
            raise Fda510kError("openFDA returned a response above the read limit.")
        payload = json.loads(raw, object_pairs_hook=_unique_pairs)
    except Fda510kError:
        raise
    except (HTTPException, OSError, ValueError, RecursionError):
        raise Fda510kError("Could not read the public FDA 510(k) dataset.") from None
    if not isinstance(payload, dict):
        raise Fda510kError("openFDA returned an unexpected response.")
    if status == 404:
        error = payload.get("error")
        if isinstance(error, dict) and error.get("code") == "NOT_FOUND":
            return None
        raise Fda510kError("openFDA returned an unrecognized not-found response.")
    return payload


def _date(value, field):
    if not isinstance(value, str) or not DATE.fullmatch(value):
        raise Fda510kError(f"The FDA result has an invalid {field}.")
    normalized = f"{value[:4]}-{value[4:6]}-{value[6:8]}" if len(value) == 8 else value
    try:
        datetime.strptime(normalized, "%Y-%m-%d")
    except ValueError:
        raise Fda510kError(f"The FDA result has an invalid {field}.") from None
    return normalized


def _dataset_update(payload):
    meta = payload.get("meta")
    if not isinstance(meta, dict):
        return None
    values = meta.get("last_updated")
    if not isinstance(values, str) or not UPDATED.fullmatch(values):
        return None
    try:
        datetime.strptime(values, "%Y-%m-%d")
    except ValueError:
        return None
    return values


def decision_from_payload(payload, expected_k_number):
    if payload is None:
        return None
    if not isinstance(payload, dict):
        raise Fda510kError("openFDA returned an unexpected response.")
    results = payload.get("results")
    if not isinstance(results, list) or len(results) != 1 or not isinstance(results[0], dict):
        raise Fda510kError("The FDA search did not return one unique published record.")
    meta = payload.get("meta")
    totals = meta.get("results") if isinstance(meta, dict) else None
    if isinstance(totals, dict):
        total = totals.get("total")
        if type(total) is not int or total != 1:
            raise Fda510kError("The FDA search did not confirm one unique published record.")
    row = results[0]
    if row.get("k_number") != expected_k_number:
        raise Fda510kError("The FDA search returned a different K-number.")
    code = row.get("decision_code")
    if not isinstance(code, str) or code not in DECISIONS:
        raise Fda510kError("The FDA record has no recognized decision code.")
    decision_date = _date(row.get("decision_date"), "decision date")
    received_date = _date(row.get("date_received"), "received date")
    return {
        "state": f"{code} · {DECISIONS[code]}",
        "decision_code": code,
        "decision_date": decision_date,
        "date_received": received_date,
        "dataset_updated_at": _dataset_update(payload),
    }


class Fda510k:
    def status(self, reference):
        k_number = parse_reference(reference)
        payload = _read_json(k_number)
        record = decision_from_payload(payload, k_number)
        read_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        if record is None:
            record = {
                "state": "No matching record in the FDA dataset",
                "decision_code": None,
                "decision_date": None,
                "date_received": None,
                "dataset_updated_at": None,
            }
        updated = record["dataset_updated_at"]
        return {
            **record,
            "events": [],
            "environment": "public",
            "retrieval": "live",
            "dataset_freshness": f"FDA dataset updated {updated}" if updated else "FDA dataset update date unavailable",
            "read_at": read_at.replace("+00:00", "Z"),
            "source": SOURCE,
            "source_url": SOURCE_URL,
            "api_url": API_URL,
            "licence_url": LICENSE_URL,
            "attribution": f"Data provided by the U.S. Food and Drug Administration (openFDA), accessed on {read_at[:10]}. {LICENSE_URL}",
        }
