"""Submit one synthetic VAT return to HMRC's stateful sandbox and match the readback."""

from contextlib import closing
from datetime import datetime, timezone
from decimal import Decimal
from http.client import HTTPException, HTTPSConnection
import json
import os
from pathlib import Path
import re
import secrets
import socket
import sqlite3
from urllib.parse import quote


HOST = "test-api.service.hmrc.gov.uk"
MATCHED = "Filed return matched"
EVENT = "VAT return processed"
BOXES = {"vatDueSales": 20, "vatDueAcquisitions": 0, "totalVatDue": 20, "vatReclaimedCurrPeriod": 5,
         "netVatDue": 15, "totalValueSalesExVAT": 100, "totalValuePurchasesExVAT": 25,
         "totalValueGoodsSuppliedExVAT": 0, "totalAcquisitionsExVAT": 0}
DESKTOP_HEADERS = {"Gov-Client-Device-ID", "Gov-Client-Screens", "Gov-Client-Timezone", "Gov-Client-User-Agent",
                   "Gov-Client-User-IDs", "Gov-Client-Window-Size"}
OPTIONAL_HEADERS = {"Gov-Client-Multi-Factor", "Gov-Vendor-License-IDs"}


class VatError(Exception):
    pass


def client_headers(file):
    """Read the consented desktop settings and collect interface data for this request."""
    try:
        import psutil
        from govapi_mcp import __version__
        with file.open("rb") as stream:
            raw = stream.read(16385)
        if len(raw) > 16384:
            raise ValueError
        headers = json.loads(raw)
        if (not isinstance(headers, dict) or not DESKTOP_HEADERS <= set(headers) <= DESKTOP_HEADERS | OPTIONAL_HEADERS
                or any(not isinstance(v, str) or not v.isascii() or not v.isprintable() for v in headers.values())
                or not all(headers.get(k) for k in DESKTOP_HEADERS)):
            raise ValueError
        interfaces = [address for addresses in psutil.net_if_addrs().values() for address in addresses]
        ips = sorted({quote(a.address, safe="") for a in interfaces if a.family in (socket.AF_INET, socket.AF_INET6)})
        macs = sorted({quote(a.address, safe="") for a in interfaces if a.family == psutil.AF_LINK and a.address})
        headers.update({"Gov-Client-Connection-Method": "DESKTOP_APP_DIRECT", "Gov-Client-Local-IPs": ",".join(ips),
                        "Gov-Client-Local-IPs-Timestamp": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
                        "Gov-Client-MAC-Addresses": ",".join(macs), "Gov-Vendor-Product-Name": "GovAPI%20Core",
                        "Gov-Vendor-Version": "GovAPI%20Core=" + __version__})
    except (ImportError, OSError, TypeError, ValueError):
        raise VatError("Check the desktop header file and the psutil installation.") from None
    return headers


class VatSandbox:
    def __init__(self, directory):
        self.directory = Path(directory).resolve()
        self.db = self.directory / "vat.sqlite"
        self.headers_file = self.directory / "desktop-headers.json"
        if (not self.directory.is_dir() or any((p / ".git").exists() for p in (self.directory, *self.directory.parents))
                or self.headers_file.resolve() != self.headers_file or self.db.resolve() != self.db):
            raise ValueError("Choose a private HMRC pilot directory outside Git.")
        self.token = os.environ.get("GOVAPI_GB_HMRC_TEST_TOKEN", "")
        self.vrn = os.environ.get("GOVAPI_GB_HMRC_TEST_VRN", "")
        self.period = os.environ.get("GOVAPI_GB_HMRC_TEST_PERIOD", "")
        if (not self.token or not self.token.isascii() or not self.token.isprintable() or
                not re.fullmatch(r"[0-9]{9}", self.vrn) or not re.fullmatch(r"[A-Za-z0-9#]{4}", self.period)):
            raise ValueError("Configure the sandbox token, test user's VRN and four-character sandbox period.")
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS filing (id INTEGER PRIMARY KEY CHECK(id=1), "
                       "alias TEXT UNIQUE, vrn TEXT, period TEXT, payload TEXT, state TEXT, bundle TEXT, processed TEXT)")
            stored = db.execute("SELECT vrn, period FROM filing WHERE id=1").fetchone()
            if stored is not None and stored != (self.vrn, self.period):
                raise ValueError("This journal belongs to another HMRC taxpayer or period.")

    def request(self, method, payload=None):
        path = "/organisations/vat/" + self.vrn + "/returns"
        headers = client_headers(self.headers_file)
        headers.update({"Authorization": "Bearer " + self.token, "Accept": "application/vnd.hmrc.1.0+json"})
        if method == "GET":
            path += "/" + quote(self.period, safe="")
        else:
            headers["Content-Type"] = "application/json"
        try:
            with closing(HTTPSConnection(HOST, timeout=12)) as connection:
                connection.request(method, path, payload, headers)
                with connection.getresponse() as response:
                    raw = response.read(65537)
                    if len(raw) > 65536 or response.headers.get_content_type() != "application/json":
                        raise ValueError
                    body = json.loads(raw, parse_float=Decimal)
                    if not isinstance(body, dict):
                        raise ValueError
                    return response.status, body
        except (HTTPException, OSError, ValueError, RecursionError):
            raise VatError("The HMRC sandbox response could not be read.") from None

    def send_one(self):
        with closing(sqlite3.connect(self.db)) as db:
            if db.execute("SELECT 1 FROM filing WHERE id=1").fetchone():
                raise VatError("An attempt already exists. Read its status before reconciling it.")
            status, reply = self.request("GET")
            if status != 404 or reply.get("code") != "NOT_FOUND":
                raise VatError("HMRC must confirm an unused sandbox period before submission.")
            alias = "vat-" + secrets.token_hex(10)
            payload = json.dumps({**BOXES, "periodKey": self.period, "finalised": True})
            # Commit the reservation before sending. An interrupted POST must never be replayed.
            with db:
                inserted = db.execute("INSERT OR IGNORE INTO filing VALUES (1,?,?,?,?,?,NULL,NULL)",
                                      (alias, self.vrn, self.period, payload, "Submission outcome unknown")).rowcount
            if not inserted:
                raise VatError("An attempt already exists. Read its status before reconciling it.")
            state, bundle, when = "Submission outcome unknown", None, None
            try:
                status, reply = self.request("POST", payload)
                if status == 201:
                    stamp = datetime.fromisoformat(reply["processingDate"])
                    number = reply["formBundleNumber"]
                    if stamp.utcoffset() is not None and isinstance(number, str) and re.fullmatch(r"[0-9]{12}", number):
                        state, bundle, when = "Sandbox accepted return", number, stamp.astimezone(timezone.utc).isoformat()
                elif 400 <= status < 500 and status not in (408, 409, 429):
                    state = "Sandbox declined request"
            except (VatError, TypeError, KeyError, ValueError, OverflowError):
                pass
            with db:
                db.execute("UPDATE filing SET state=?, bundle=?, processed=? WHERE id=1", (state, bundle, when))
        return {"operation": alias, "state": state, "environment": "test"}

    def status(self, reference=None):
        with closing(sqlite3.connect(self.db.as_uri() + "?mode=ro", uri=True)) as db:
            row = db.execute("SELECT alias,vrn,period,payload,state,bundle,processed FROM filing WHERE id=1").fetchone()
        if reference and (not row or row[0] != reference):
            raise KeyError
        if not row:
            return {"environment": "test", "operation": None, "state": "Ready", "events": []}
        alias, vrn, period, payload, state, bundle, when = row
        if (vrn, period) != (self.vrn, self.period):
            raise VatError("The journal belongs to another taxpayer or period.")
        result = {"environment": "test", "operation": alias, "state": state, "events": []}
        if state == "Sandbox declined request":
            return result
        code, body = self.request("GET")
        if code == 404 and body.get("code") == "NOT_FOUND":
            return result
        original = json.loads(payload)
        if (code != 200 or body.get("periodKey") != period
                or any(type(body.get(k)) not in (int, Decimal) or body[k] != original[k] for k in BOXES)):
            raise VatError("HMRC did not return the same period and nine VAT values.")
        if bundle and when:
            result.update(state=MATCHED, events=[{"type": EVENT, "timestamp": when}])
        else:
            result["state"] = "Matching return visible; processing receipt unavailable"
        return result
