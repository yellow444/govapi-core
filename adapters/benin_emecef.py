"""Create and separately confirm one synthetic sale through the DGI e-MECeF TEST API."""

from contextlib import closing
from datetime import datetime
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
import json
from pathlib import Path
import re
import secrets
import sqlite3

from adapters.submission_status import SubmissionStatusError


HOST = "developper.impots.bj"
BASE = "/sygmef-emcf/api/invoice"
ALIAS = "my-emecef-test"
PILOT = "@emecef-test-sale"
KIND = "e-MECeF TEST sale"
JOURNAL = "DGI e-MECeF TEST · local invoice journal"
LIVE = "DGI e-MECeF TEST · pending requests and invoice details"
EMPTY = "Not submitted"
CREATE_UNKNOWN = "Create attempt reserved; outcome unconfirmed"
CREATED = "Create response received"
PENDING = "Selected synthetic sale pending confirmation"
UNVERIFIED = "Selected sale could not be verified as pending"
CONFIRM_UNKNOWN = "Confirmation attempt reserved; outcome unconfirmed"
CONFIRMED = "DGI confirmation security elements received"
AMOUNT = 100
ITEM = "GovAPI synthetic TEST item"
OPERATOR = "GovAPI TEST"
LIMIT = 256 * 1024


def unique_json(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Ambiguous e-MECeF response.")
    return result


def exchange(token, method, path, body=None):
    headers = {"Authorization": "Bearer " + token, "Accept": "application/json"}
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode("utf-8")
    try:
        with closing(HTTPSConnection(HOST, timeout=7)) as client:
            client.request(method, path, data, headers)
            with client.getresponse() as reply:
                if reply.status != 200 or reply.headers.get_content_type() != "application/json":
                    raise SubmissionStatusError("DGI TEST returned an unsuccessful or unexpected response.")
                raw = reply.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise ValueError
        result = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_json)
        if not isinstance(result, dict) or result.get("errorCode") not in (None, "") or result.get("errorDesc") not in (None, ""):
            raise ValueError
        return result
    except (HTTPException, OSError, ValueError):
        raise SubmissionStatusError("The e-MECeF TEST response could not be matched.") from None


def matched_receipt(reply, device, uid):
    if reply.get("nim") != device or reply.get("uid") not in (None, uid):
        return False
    code, counters, stamp, qr = (reply.get(k) for k in ("codeMECeFDGI", "counters", "dateTime", "qrCode"))
    if not all(isinstance(v, str) and 0 < len(v) <= 1024 and v.isprintable() for v in (code, counters, stamp, qr)):
        return False
    sequence = re.fullmatch(r"([0-9]{1,12})/([0-9]{1,12}) FV", counters)
    if (not re.fullmatch(r"(?:[A-Z0-9]{4}-){5}[A-Z0-9]{4}", code) or not sequence
            or not 1 <= int(sequence[1]) <= int(sequence[2]) or not qr.strip()):
        return False
    try:
        return datetime.strptime(stamp, "%d/%m/%Y %H:%M:%S").strftime("%d/%m/%Y %H:%M:%S") == stamp
    except ValueError:
        return False


class EmecefTest:
    def __init__(self, directory, issuer, device, token):
        if not re.fullmatch(r"[0-9]{13}", issuer) or not re.fullmatch(r"[A-Za-z0-9-]{3,32}", device):
            raise ValueError("Set the approved TEST issuer IFU and device NIM.")
        if token and (not re.fullmatch(r"[A-Za-z0-9._~+/=-]{1,8192}", token)):
            raise ValueError("Use the local DGI TEST bearer token.")
        self.issuer, self.device, self.token = issuer, device, token
        self.scope = sha256(f"{HOST}|{BASE}|{issuer}|{device}|{ITEM}|{AMOUNT}|FV|A".encode()).hexdigest()
        root = Path(directory).expanduser().resolve()
        self.db = root / "emecef-test.sqlite3"
        if (not root.is_dir() or any((p / ".git").exists() for p in (root, *root.parents))
                or self.db != self.db.resolve() or self.db.exists() and not self.db.is_file()):
            raise ValueError("Use a private e-MECeF journal directory outside Git.")
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS sale (slot INTEGER PRIMARY KEY CHECK(slot=1), scope TEXT NOT NULL, "
                       "marker TEXT NOT NULL, stage TEXT NOT NULL, uid TEXT, receipt TEXT)")
            self.row(db)

    def row(self, db):
        db.row_factory = sqlite3.Row
        row = db.execute("SELECT * FROM sale WHERE slot=1").fetchone()
        if row and row["scope"] != self.scope:
            raise ValueError("This journal belongs to a different issuer, device or synthetic sale.")
        return row

    def account(self):
        if not self.token:
            raise ValueError("A local e-MECeF TEST token is required.")
        info = exchange(self.token, "GET", BASE)
        if info.get("status") is not True or info.get("ifu") != self.issuer or info.get("nim") != self.device:
            raise SubmissionStatusError("DGI TEST did not return the configured issuer and device.")
        return info

    def payload(self, marker):
        return {"ifu": self.issuer, "type": "FV", "operator": {"name": OPERATOR},
                "items": [{"code": marker, "name": ITEM, "price": AMOUNT, "quantity": 1, "taxGroup": "A"}]}

    def draft(self):
        with closing(sqlite3.connect(self.db)) as db:
            row = self.row(db)
            if row:
                return {"state": row["stage"]}
            self.account()
            marker = "GA" + secrets.token_hex(10)
            with db:
                db.execute("BEGIN IMMEDIATE")
                row = self.row(db)
                if row:
                    return {"state": row["stage"]}
                db.execute("INSERT INTO sale(slot,scope,marker,stage) VALUES(1,?,?,?)", (self.scope, marker, CREATE_UNKNOWN))
            try:
                response = exchange(self.token, "POST", BASE, self.payload(marker))
            except SubmissionStatusError:
                return {"state": CREATE_UNKNOWN}
            uid = response.get("uid")
            if (not isinstance(uid, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}", uid)
                    or type(response.get("total")) not in (int, float) or response["total"] != AMOUNT):
                return {"state": CREATE_UNKNOWN}
            with db:
                db.execute("UPDATE sale SET stage=?, uid=? WHERE slot=1", (CREATED, uid))
            return {"state": CREATED}

    def pending(self, row):
        pending = self.account()
        items, count = pending.get("pendingRequestsList"), pending.get("pendingRequestsCount")
        if (not isinstance(items, list) or type(count) is not int or count != len(items)
                or any(not isinstance(entry, dict) for entry in items)
                or sum(entry.get("uid") == row["uid"] for entry in items) != 1):
            return False
        detail = exchange(self.token, "GET", BASE + "/" + row["uid"])
        lines = detail.get("items")
        customer = detail.get("client")
        if customer is not None and (not isinstance(customer, dict) or any(value not in (None, "") for value in customer.values())):
            return False
        if (detail.get("ifu") != self.issuer or detail.get("type") != "FV" or detail.get("uid") not in (None, row["uid"])
                or detail.get("reference") not in (None, "") or detail.get("aib") not in (None, "")
                or detail.get("payment") not in (None, [], [{"name": "ESPECES", "amount": AMOUNT}])
                or not isinstance(detail.get("operator"), dict) or detail["operator"].get("name") != OPERATOR
                or not isinstance(lines, list) or len(lines) != 1 or not isinstance(lines[0], dict)):
            return False
        item = lines[0]
        return (type(item.get("price")) in (int, float) and type(item.get("quantity")) in (int, float)
                and all(item.get(key) == value for key, value in self.payload(row["marker"])["items"][0].items())
                and item.get("taxSpecific") in (None, 0) and item.get("originalPrice") in (None, 0, AMOUNT)
                and not item.get("priceModification"))

    def confirm(self):
        with closing(sqlite3.connect(self.db)) as db:
            row = self.row(db)
            if not row:
                raise ValueError("Create and check the synthetic sale first.")
            if row["stage"] != CREATED:
                return {"state": row["stage"]}
            if not self.pending(row):
                raise ValueError("The UID, issuer, device and synthetic sale must match before confirmation.")
            with db:
                claimed = db.execute("UPDATE sale SET stage=? WHERE slot=1 AND scope=? AND uid=? AND stage=?",
                                     (CONFIRM_UNKNOWN, self.scope, row["uid"], CREATED)).rowcount
            if not claimed:
                return {"state": self.row(db)["stage"]}
            try:
                reply = exchange(self.token, "PUT", BASE + "/" + row["uid"] + "/confirm")
            except SubmissionStatusError:
                return {"state": CONFIRM_UNKNOWN}
            names = ("nim", "codeMECeFDGI", "qrCode", "counters", "dateTime")
            if not matched_receipt(reply, self.device, row["uid"]):
                return {"state": CONFIRM_UNKNOWN}
            with db:
                db.execute("UPDATE sale SET stage=?, receipt=? WHERE slot=1",
                           (CONFIRMED, json.dumps({field: reply[field] for field in names})))
            return {"state": CONFIRMED}

    def status(self, reference):
        if reference != PILOT:
            raise ValueError("Select the local synthetic e-MECeF sale.")
        with closing(sqlite3.connect(self.db)) as db:
            row = self.row(db)
        state, source = (row["stage"] if row else EMPTY), JOURNAL
        if state == CREATED and self.token:
            state, source = (PENDING if self.pending(row) else UNVERIFIED), LIVE
        return {"state": state, "kind": KIND, "source": source, "environment": "test", "events": []}

    def archive_binding(self):
        with closing(sqlite3.connect(self.db)) as db:
            row = self.row(db)
        if not row or row["stage"] != CONFIRMED or not row["receipt"]:
            raise ValueError("The e-MECeF journal has no matched confirmation security elements.")
        return sha256(f"{self.scope}|{row['marker']}|{row['uid']}|{row['receipt']}".encode()).hexdigest()
