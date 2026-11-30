"""Read the print status of a specific Ethiopian MoR receipt-book order."""
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
import json
import re

from adapters.ocds_archive import unique_fields
from adapters.submission_status import SubmissionStatusError
from public_case_watch import ET_SOURCE, ET_STATES, ET_URL


HOST = "www.mor.gov.et"
PREFIX = "/website-api/invoices/"
LIMIT = 512 * 1024
MISMATCH = "The ministry response did not confirm the selected taxpayer, order and serial range."


def selector(reference):
    parts = reference.split("|")
    if len(parts) != 4:
        raise ValueError("Select the main TIN, full taxpayer name, order number and printed serial range.")
    tin, name, number, serials = parts
    bounds = re.fullmatch(r"([0-9]{1,14})-([0-9]{1,14})", serials)
    if (not re.fullmatch(r"[0-9]{10}", tin) or not 1 <= len(name) <= 300
            or not name.isprintable() or name != name.strip() or not re.fullmatch(r"[1-9][0-9]{0,15}", number)
            or not bounds or int(bounds[1]) > int(bounds[2])):
        raise ValueError("Use the exact main TIN, taxpayer name, order number and serial range shown by MoR.")
    return tin, name, int(number), serials


def binding(reference):
    selector(reference)
    return sha256(("et|" + reference).encode()).hexdigest()


def order_state(raw, name, number, serials):
    try:
        if len(raw) > LIMIT:
            raise ValueError
        data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_fields)
        if data["taxpayer"]["name"] != name or not isinstance(data["orders"], list):
            raise ValueError
        matches = [row for row in data["orders"] if isinstance(row, dict)
                   and type(row.get("ORDER_NUMBER")) is int and row["ORDER_NUMBER"] == number
                   and row.get("FROM_TO") == serials]
        if len(matches) != 1:
            raise ValueError
        return ET_STATES[matches[0]["STATUS"]]
    except (ValueError, KeyError, TypeError, RecursionError):
        raise SubmissionStatusError(MISMATCH) from None


class ReceiptBookOrder:
    def status(self, reference):
        tin, name, number, serials = selector(reference)
        connection = HTTPSConnection(HOST, timeout=12)
        try:
            connection.request("GET", PREFIX + tin, headers={"Accept": "application/json"})
            response = connection.getresponse()
            if response.status != 200 or response.headers.get_content_type() != "application/json":
                raise SubmissionStatusError("The ministry did not return a receipt-order response.")
            raw = response.read(LIMIT + 1)
        except (HTTPException, OSError):
            raise SubmissionStatusError("Could not reach the ministry receipt-order service.") from None
        finally:
            connection.close()
        return {"state": order_state(raw, name, number, serials), "environment": "prod", "source": ET_SOURCE,
                "source_url": ET_URL, "retrieval": "live", "events": []}
