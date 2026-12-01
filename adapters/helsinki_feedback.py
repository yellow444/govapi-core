"""Read the status of a single published Helsinki Open311 request."""

from contextlib import closing
from datetime import datetime, timezone
from http.client import HTTPException, HTTPSConnection
import json
import re

from adapters.submission_status import SubmissionStatusError
from public_case_watch import HELSINKI_SOURCE, HELSINKI_URL


HOST = "palautteet.hel.fi"
BASE_PATH = "/public-api/open311-public-service/v1/requests/"
REFERENCE = re.compile(r"helsinki:([1-9][0-9]{0,18})")
KIND = "Helsinki public feedback"
LIMIT = 256 * 1024
UPDATED = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|[+-][0-9]{2}:[0-5][0-9])")


def distinct_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError
    return fields


def published_feedback(raw, expected):
    try:
        if len(raw) > LIMIT:
            raise ValueError
        rows = json.loads(raw, object_pairs_hook=distinct_fields)
        if not isinstance(rows, list) or len(rows) != 1 or not isinstance(rows[0], dict):
            raise ValueError
        row = rows[0]
        if row.get("service_request_id") != expected or row.get("status") not in ("PROCESSING", "READY"):
            raise ValueError
        latest = row.get("updated_datetime")
        if not isinstance(latest, str) or not UPDATED.fullmatch(latest):
            raise ValueError
        stamp = datetime.fromisoformat(latest).astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    except (TypeError, ValueError, OverflowError, RecursionError):
        raise SubmissionStatusError("No unambiguous published Helsinki feedback status was available.") from None
    return {"kind": KIND, "state": row["status"], "updated_datetime": stamp,
            "environment": "prod", "source": HELSINKI_SOURCE, "source_url": HELSINKI_URL, "events": []}


class FinlandRecords:
    def __init__(self, qa, prh=None):
        self.qa = qa
        self.prh = prh

    def status(self, reference):
        if reference.startswith("prh:"):
            if self.prh is None:
                raise ValueError("Configure a PRH company status reference.")
            return self.prh.status(reference)
        if not reference.startswith("helsinki:"):
            if self.qa is None:
                raise ValueError("Configure a Suomi.fi QA sender to read its outbound events.")
            return {**self.qa.status(reference), "kind": "outbound message event"}
        match = REFERENCE.fullmatch(reference)
        if not match:
            raise ValueError("Configure a numeric Helsinki public feedback reference.")
        try:
            with closing(HTTPSConnection(HOST, timeout=10)) as connection:
                connection.request("GET", BASE_PATH + match[1] + ".json",
                                   headers={"Accept": "application/json", "User-Agent": "GovAPI-Core/1"})
                with connection.getresponse() as response:
                    if response.status != 200 or response.headers.get_content_type() != "application/json":
                        raise SubmissionStatusError("The Helsinki public feedback record is unavailable.")
                    raw = response.read(LIMIT + 1)
        except (HTTPException, OSError):
            raise SubmissionStatusError("Could not read the City of Helsinki feedback service.") from None
        return published_feedback(raw, match[1])
