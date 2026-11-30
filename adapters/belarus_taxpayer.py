"""Read one selected organization in the Belarusian public taxpayer register."""
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
import json
import re
from urllib.parse import urlencode

from adapters.submission_status import SubmissionStatusError
from public_case_watch import BY_ACTIVE, BY_SOURCE, BY_URL, by_registration

HOST = "grp.nalog.gov.by"
PATH = "/api/grp-public/data"
LIMIT = 32768


def selector(reference):
    parts = reference.split("|")
    if len(parts) != 3:
        raise ValueError("Select the taxpayer number, full registered name and registration date.")
    number, name, day = parts
    if (not re.fullmatch(r"[0-9]{9}", number) or not 1 <= len(name) <= 500
            or not name.isprintable() or name != name.strip()):
        raise ValueError("Use the numeric UNP and full legal name from the selected GRP record.")
    by_registration(day)
    return number, name, day


def binding(reference):
    selector(reference)
    return sha256(("by|" + reference).encode()).hexdigest()


def unique_fields(pairs):
    row = dict(pairs)
    if len(row) != len(pairs):
        raise ValueError
    return row


def active_record(raw, number, name, day):
    try:
        if len(raw) > LIMIT:
            raise ValueError
        data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_fields)
        row = data["row"]
        if not isinstance(row, dict) or (row.get("vunp"), row.get("vnaimp"), row.get("dreg")) != (number, name, day):
            raise ValueError
        if row.get("ckodsost") != "1" or row.get("vkods") != "Действующий":
            raise ValueError
    except (ValueError, KeyError, TypeError, RecursionError):
        raise SubmissionStatusError("The GRP response did not confirm the selected active taxpayer registration.") from None
    return {"state": BY_ACTIVE, "source": BY_SOURCE, "source_url": BY_URL,
            "registration_date": day, "retrieval": "live", "events": []}


class BelarusTaxpayer:
    def status(self, reference):
        number, name, day = selector(reference)
        query = urlencode({"unp": number, "charset": "UTF-8", "type": "json"})
        connection = HTTPSConnection(HOST, timeout=10)
        try:
            connection.request("GET", PATH + "?" + query, headers={"Accept": "application/json"})
            response = connection.getresponse()
            if response.status != 200 or response.headers.get_content_type() != "application/json":
                raise SubmissionStatusError("The public GRP service did not return a registry record.")
            raw = response.read(LIMIT + 1)
        except (OSError, HTTPException):
            raise SubmissionStatusError("Could not read the public GRP service.") from None
        finally:
            connection.close()
        return active_record(raw, number, name, day)


def case_binding(reference):
    if reference.startswith("spt-import|"):
        from adapters.belarus_spt_import import binding as receipt_binding
        return receipt_binding(reference)
    return binding(reference)


class BelarusRecords:
    def __init__(self, receipt_directory):
        self.receipt_directory = receipt_directory

    def status(self, reference):
        if reference.startswith("spt-import|"):
            from adapters.belarus_spt_import import ImportReceipt
            if not self.receipt_directory:
                raise ValueError("Set GOVAPI_BY_SPT_DIR to your private receipt directory.")
            return ImportReceipt(self.receipt_directory).status(reference)
        return BelarusTaxpayer().status(reference)
