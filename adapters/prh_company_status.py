"""Read allowlisted company-status fields from PRH's public YTJ open data."""

from contextlib import closing
from datetime import datetime, timezone
from http.client import HTTPException, HTTPSConnection
import json
import re
from urllib.parse import urlencode

from adapters.submission_status import SubmissionStatusError


HOST = "avoindata.prh.fi"
PATH = "/opendata-ytj-api/v3/companies"
SOURCE = "PRH Finnish Business Information System open data"
SOURCE_URL = "https://avoindata.prh.fi/en"
LICENCE_URL = "https://creativecommons.org/licenses/by/4.0/"
ATTRIBUTION = "Source: Finnish Patent and Registration Office (PRH), Finnish Business Information System open data; CC BY 4.0."
KIND = "PRH Finnish Trade Register company status"
LIMIT = 256 * 1024
REFERENCE = re.compile(r"prh:([0-9]{7}-[0-9])")
CODE = re.compile(r"[A-Za-z0-9_-]{1,32}")
DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
RECORD_MODIFIED = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}")
SITUATIONS = {"SANE", "SELTILA", "KONK"}


class PrhNotFound(SubmissionStatusError):
    """The exact Business ID returned no company record."""


class PrhAmbiguous(SubmissionStatusError):
    """PRH returned more than one result for an exact Business ID."""


class PrhUnavailable(SubmissionStatusError):
    """PRH could not provide one valid record."""


def distinct_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError
    return fields


def parse_reference(reference):
    match = REFERENCE.fullmatch(reference)
    if not match:
        raise ValueError("Use prh:<seven digits>-<one digit> for a Finnish Business ID.")
    return match[1]


def _date(value, optional=True):
    if value is None and optional:
        return None
    if not isinstance(value, str) or not DATE.fullmatch(value):
        raise ValueError
    datetime.strptime(value, "%Y-%m-%d")
    return value


def _code(value, optional=False):
    if value is None and optional:
        return None
    if not isinstance(value, str) or not CODE.fullmatch(value):
        raise ValueError
    return value


def published_company(raw, expected_business_id, read_at):
    """Validate one exact match and project only source status/date fields."""
    try:
        if len(raw) > LIMIT:
            raise ValueError
        payload = json.loads(raw, object_pairs_hook=distinct_fields)
        if not isinstance(payload, dict) or type(payload.get("totalResults")) is not int:
            raise ValueError
        rows = payload.get("companies")
        if not isinstance(rows, list):
            raise ValueError
        total = payload["totalResults"]
        if total == 0 and not rows:
            raise PrhNotFound("PRH has no published company record for this Business ID.")
        if total > 1 or len(rows) > 1:
            raise PrhAmbiguous("PRH returned multiple company records for this Business ID.")
        if total != 1 or len(rows) != 1 or not isinstance(rows[0], dict):
            raise ValueError
        row = rows[0]
        business_id = row.get("businessId")
        if not isinstance(business_id, dict) or business_id.get("value") != expected_business_id:
            raise ValueError
        trade_status = _code(row.get("tradeRegisterStatus"))
        business_status = _code(row.get("status"), optional=True)
        modified = row.get("lastModified")
        if not isinstance(modified, str) or not RECORD_MODIFIED.fullmatch(modified):
            raise ValueError
        datetime.strptime(modified, "%Y-%m-%dT%H:%M:%S")
        situations = row.get("companySituations", [])
        if not isinstance(situations, list):
            raise ValueError
        projected_situations = []
        for situation in situations:
            if not isinstance(situation, dict) or situation.get("type") not in SITUATIONS:
                raise ValueError
            projected_situations.append({
                "code": situation["type"],
                "registered_on": _date(situation.get("registrationDate")),
                "ended_on": _date(situation.get("endDate")),
            })
        registered_on = _date(row.get("registrationDate"))
        ended_on = _date(row.get("endDate"))
    except PrhNotFound:
        raise
    except PrhAmbiguous:
        raise
    except (TypeError, ValueError, OverflowError, RecursionError, UnicodeDecodeError):
        raise PrhUnavailable("PRH returned an incomplete or invalid company status record.") from None

    return {
        "kind": KIND,
        "state": "Company record matched; source status codes follow",
        "events": [],
        "environment": "prod",
        "trade_register_status_code": trade_status,
        "business_id_status_code": business_status,
        "company_situations": projected_situations,
        "registration_date": registered_on,
        "end_date": ended_on,
        # PRH defines lastModified without a timezone; preserve that source value.
        "record_last_modified": modified,
        "read_at": read_at,
        "source": SOURCE,
        "source_url": SOURCE_URL,
        "licence_url": LICENCE_URL,
        "attribution": ATTRIBUTION,
    }


class PrhCompanyStatus:
    def status(self, reference):
        business_id = parse_reference(reference)
        request_path = PATH + "?" + urlencode({"businessId": business_id})
        try:
            with closing(HTTPSConnection(HOST, timeout=8)) as connection:
                connection.request("GET", request_path, headers={
                    "Accept": "application/json",
                    "User-Agent": "GovAPI-Core/1",
                })
                with connection.getresponse() as response:
                    if response.status != 200 or response.headers.get_content_type() != "application/json":
                        raise PrhUnavailable("PRH did not return a JSON company status record.")
                    raw = response.read(LIMIT + 1)
        except PrhUnavailable:
            raise
        except (HTTPException, OSError):
            raise PrhUnavailable("Could not read the PRH public company status service.") from None
        read_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        return published_company(raw, business_id, read_at)
