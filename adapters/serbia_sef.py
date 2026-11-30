"""Read a SEF demo sales invoice and its changes on an operator-selected day."""

from datetime import date, datetime
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
import json
import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from adapters.submission_status import SubmissionStatusError, get_json


HOST = "demoefaktura.mfin.gov.rs"
STATES = {"New", "Draft", "Sent", "Paid", "Mistake", "OverDue", "Archived", "Sending",
          "Deleted", "Approved", "Rejected", "Cancelled", "Storno", "Unknown"}
STAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,7})?(?:Z|[+-][0-9]{2}:[0-9]{2})?")


def parse_reference(reference):
    match = re.fullmatch(r"([1-9][0-9]{0,18})(?:\|([0-9]{4}-[0-9]{2}-[0-9]{2}))?", reference)
    if not match or int(match[1]) > 2**63 - 1:
        raise ValueError("Use the positive SEF invoice ID and an optional |YYYY-MM-DD.")
    return match[1], date.fromisoformat(match[2]) if match[2] else None


def invoice_binding(reference):
    number, _ = parse_reference(reference)
    return sha256(f"rs|sef-demo|{number}".encode()).hexdigest()


def provider_time(value):
    if not isinstance(value, str) or not STAMP.fullmatch(value):
        raise ValueError("Unrecognized SEF timestamp.")
    datetime.fromisoformat(value)
    return value


def daily_changes(api_key, day):
    try:
        today = datetime.now(ZoneInfo("Europe/Belgrade")).date()
    except ZoneInfoNotFoundError:
        raise SubmissionStatusError("Install tzdata on this Core host to check the SEF reporting date.") from None
    if day >= today:
        raise SubmissionStatusError("Choose a past Serbian calendar date for the SEF change search.")
    connection = HTTPSConnection(HOST, timeout=12)
    limit = 2 * 1024 * 1024
    try:
        # SEF defines this empty-body POST as a date-based search.
        connection.request("POST", "/api/publicApi/sales-invoice/changes?date=" + day.isoformat(), body=b"",
                           headers={"ApiKey": api_key, "Accept": "application/json"})
        with connection.getresponse() as response:
            if response.status != 200:
                raise SubmissionStatusError("SEF did not return the daily sales invoice changes.")
            raw = response.read(limit + 1)
            if len(raw) > limit:
                raise SubmissionStatusError("SEF returned an oversized daily change list.")
            rows = json.loads(raw)
    except (OSError, HTTPException, ValueError, RecursionError):
        raise SubmissionStatusError("The SEF daily sales invoice changes could not be read.") from None
    finally:
        connection.close()
    if not isinstance(rows, list):
        raise SubmissionStatusError("Expected the SEF organization's daily change list.")
    return rows


def invoice_events(rows, number, day):
    events = {}
    try:
        for row in rows:
            # Accept either documented casing. Mixing them would make attribution ambiguous.
            names = ("salesInvoiceId", "eventId", "newInvoiceStatus", "date")
            capitals = ("SalesInvoiceId", "EventId", "NewInvoiceStatus", "Date")
            if not isinstance(row, dict):
                raise ValueError
            if "SalesInvoiceId" in row:
                names, capitals = capitals, names
            if any(key in row for key in capitals):
                raise ValueError
            invoice_id = row[names[0]]
            if type(invoice_id) is not int or invoice_id <= 0:
                raise ValueError
            if invoice_id != int(number):
                continue
            event_id, state, stamp = (row[key] for key in names[1:])
            if type(event_id) is not int or not 0 < event_id < 2**31 or state not in STATES:
                raise ValueError
            timestamp = provider_time(stamp)
            if timestamp[:10] != day.isoformat():
                raise ValueError
            key = sha256(f"rs|sef-demo|{number}|{event_id}".encode()).hexdigest()
            event = {"key": key, "type": state, "timestamp": timestamp}
            if events.setdefault(key, event) != event:
                raise ValueError
    except (KeyError, TypeError, ValueError):
        raise SubmissionStatusError("SEF returned an ambiguous or invalid invoice change.") from None
    return list(events.values())


class SefStatus:
    reference_binding = staticmethod(invoice_binding)

    def __init__(self, api_key):
        if not re.fullmatch(r"[!-~]{1,512}", api_key):
            raise ValueError("Use a SEF demo API key.")
        self.api_key = api_key

    def status(self, reference):
        number, day = parse_reference(reference)
        payload = get_json(HOST, "/api/publicApi/sales-invoice?invoiceId=" + number,
                           api_key=self.api_key, api_key_header="ApiKey")
        # The deployed OpenAPI uses camel case. The ministry's example uses Pascal case.
        if "invoiceId" in payload and "InvoiceId" not in payload and "Status" not in payload:
            invoice_id, state = payload["invoiceId"], payload.get("status")
        elif "InvoiceId" in payload and "invoiceId" not in payload and "status" not in payload:
            invoice_id, state = payload["InvoiceId"], payload.get("Status")
        else:
            raise SubmissionStatusError("Ambiguous SEF invoice response.")
        if type(invoice_id) is not int or invoice_id != int(number) or not isinstance(state, str) or state not in STATES:
            raise SubmissionStatusError("The selected SEF invoice and status could not be confirmed.")
        if day is not None:
            events = invoice_events(daily_changes(self.api_key, day), number, day)
            return {"state": state, "events": events, "change_date": day.isoformat()}
        return {"state": state, "events": []}
