"""Read a single Chicago 311 public record or a locally saved SODA response."""

from contextlib import closing
from datetime import datetime
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
import json
from pathlib import Path
import re
from urllib.parse import urlencode

from public_case_watch import PUBLIC_LABELS, PUBLIC_SOURCES


KIND = "Chicago 311 service request"
SELECTOR = re.compile(r"chicago:(live|saved):(SR[0-9]{2}-[0-9]{8})")
HOST = "data.cityofchicago.org"
RESOURCE = "/resource/v6vf-nfxy.json"
COLUMNS = "sr_number,status,created_date,last_modified_date,closed_date"
MAX_BYTES = 64 * 1024
LOCAL_TIME = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?")


class ChicagoError(Exception):
    pass


def selector(reference):
    match = SELECTOR.fullmatch(reference)
    if not match:
        raise ValueError("Choose a Chicago 311 reference with a mode and SR number.")
    return match.groups()


def live_binding(reference):
    mode, number = selector(reference)
    if mode != "live":
        raise ValueError("The Bell archive requires a live Chicago 311 reference.")
    return sha256(f"us:chicago-311:{number}".encode("ascii")).hexdigest()


def live_row(number):
    query = urlencode({"sr_number": number, "$select": COLUMNS, "$limit": 2})
    try:
        with closing(HTTPSConnection(HOST, timeout=12)) as conn:
            conn.request("GET", f"{RESOURCE}?{query}", headers={"Accept": "application/json",
                                                               "User-Agent": "GovAPI-Core/1"})
            with conn.getresponse() as response:
                if response.status != 200 or response.headers.get_content_type() != "application/json":
                    raise ChicagoError("The Chicago data portal did not return a public JSON row.")
                return response.read(MAX_BYTES + 1)
    except (HTTPException, OSError):
        raise ChicagoError("Could not read the Chicago data portal.") from None


def distinct_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError
    return result


def project(raw, number, mode):
    try:
        if len(raw) > MAX_BYTES:
            raise ValueError
        rows = json.loads(raw, object_pairs_hook=distinct_fields)
        if not isinstance(rows, list) or len(rows) != 1 or not isinstance(rows[0], dict):
            raise ValueError
        row = rows[0]
        if row.get("sr_number") != number or row.get("status") not in PUBLIC_LABELS["us"]:
            raise ValueError
        dates = {}
        for field in ("created_date", "last_modified_date", "closed_date"):
            value = row.get(field)
            if value is None and field != "created_date":
                continue
            if not isinstance(value, str) or not LOCAL_TIME.fullmatch(value):
                raise ValueError
            dates[field + "_local"] = datetime.fromisoformat(value).isoformat()
    except (TypeError, ValueError, OverflowError, RecursionError):
        raise ChicagoError("No unambiguous Chicago 311 status for the selected request.") from None
    source, url = PUBLIC_SOURCES["us"]
    return {"kind": KIND, "state": row["status"], "source": source, "source_url": url,
            "retrieval": mode, "events": [], **dates}


class USRecords:
    def __init__(self, uscis, config_dir, references):
        self.uscis = uscis
        self.directory = config_dir
        for alias, value in references.items():
            ref = value.strip()
            if ref.startswith("chicago:"):
                _, number = selector(ref)
                if number.lower() in alias:
                    raise ValueError("Keep the Chicago request number out of its public-facing alias.")

    def status(self, reference):
        if not reference.startswith("chicago:"):
            return self.uscis.status(reference)
        mode, number = selector(reference)
        if mode == "live":
            raw = live_row(number)
        else:
            path = Path(self.directory) / f"{number}.json"
            try:
                with path.open("rb") as stream:
                    raw = stream.read(MAX_BYTES + 1)
            except OSError:
                raise ChicagoError("Place the selected Chicago JSON export beside the local configuration.") from None
        return project(raw, number, mode)
