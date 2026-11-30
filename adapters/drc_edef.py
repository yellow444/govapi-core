"""One fixed synthetic sale for a DGI-approved e-DEF TEST issuer."""
from contextlib import closing
from datetime import datetime
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
import json
import re

from adapters.fiscal_test_sale import CONFIRMED, SingleTestSale
from adapters.submission_status import SubmissionStatusError

HOST = "developper.dgirdc.cd"
BASE = "/edef/api/invoice"
ALIAS = "my-edef-test"
PILOT = "@edef-test-sale"
KIND = "DGI RDC e-DEF TEST sale"
JOURNAL = "DGI RDC e-DEF TEST · local sale journal"
LIVE = "DGI RDC e-DEF TEST · pending requests and invoice details"
AMOUNT = 100
ITEM = "GovAPI synthetic TEST item"
OPERATOR = "GovAPI TEST"
LIMIT = 256 * 1024


def distinct(pairs):
    decoded = dict(pairs)
    if len(decoded) != len(pairs):
        raise ValueError("Duplicate e-DEF property.")
    return decoded


def exchange(token, method, path, body=None):
    headers = {"Authorization": "Bearer " + token, "Accept": "application/json"}
    raw = None
    if body is not None:
        raw = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    try:
        with closing(HTTPSConnection(HOST, timeout=7)) as conn:
            conn.request(method, path, body=raw, headers=headers)
            with conn.getresponse() as response:
                if response.status != 200 or response.headers.get_content_type() != "application/json":
                    raise ValueError
                data = response.read(LIMIT + 1)
        if len(data) > LIMIT:
            raise ValueError
        result = json.loads(data, object_pairs_hook=distinct)
        if not isinstance(result, dict) or any(result.get(k) not in (None, "") for k in ("errorCode", "errorDesc")):
            raise ValueError
        return result
    except (HTTPException, OSError, ValueError, RecursionError):
        raise SubmissionStatusError("DGI e-DEF TEST did not return a usable response.") from None


def exact_number(number, expected):
    return type(number) in (int, float) and number == expected


def totals_match(totals):
    return (isinstance(totals, dict) and exact_number(totals.get("total"), AMOUNT)
            and exact_number(totals.get("vtotal"), 0) and not totals.get("errorCode") and not totals.get("errorDesc"))


class EdefTest(SingleTestSale):
    filename = "edef-test.sqlite3"
    pilot, kind, journal_source, live_source = PILOT, KIND, JOURNAL, LIVE

    def __init__(self, directory, issuer, device, software, token):
        if (not re.fullmatch(r"[A-Za-z0-9-]{3,32}", issuer) or not re.fullmatch(r"[A-Za-z]{2}[0-9]{8}-[0-9]{1,3}", device)
                or not re.fullmatch(r"[A-Za-z0-9-]{1,10}", software)):
            raise ValueError("Set the approved DGI TEST issuer NIF, device NIM and SFE identifier ISF.")
        if token and not re.fullmatch(r"[A-Za-z0-9._~+/=-]{1,8192}", token):
            raise ValueError("Use the locally issued e-DEF TEST bearer token.")
        self.issuer, self.device, self.software, self.token = issuer, device, software, token
        self.scope = sha256(f"{HOST}|{BASE}|{issuer}|{device}|{software}|{ITEM}|{AMOUNT}|FV|A".encode()).hexdigest()
        self.open_journal(directory)

    def account(self):
        if not self.token:
            raise ValueError("A local e-DEF TEST bearer token is required.")
        account = exchange(self.token, "GET", BASE)
        if account.get("status") is not True or account.get("nif") != self.issuer or account.get("nim") != self.device:
            raise SubmissionStatusError("The e-DEF TEST issuer or device did not match.")
        return account

    def payload(self, marker):
        return {"nif": self.issuer, "rn": marker, "mode": "ttc", "isf": self.software, "type": "FV",
                "items": [{"code": marker, "type": "BIE", "name": ITEM, "price": AMOUNT, "quantity": 1, "taxGroup": "A"}],
                "client": {"type": "PP", "name": "GovAPI TEST customer"}, "operator": {"name": OPERATOR},
                "payment": [{"name": "ESPECES", "amount": AMOUNT}]}

    def prepare(self):
        self.account()
        groups = exchange(self.token, "GET", "/edef/api/info/taxGroups")
        if not exact_number(groups.get("a"), 0):
            raise SubmissionStatusError("The selected TEST tax group is unavailable.")

    def submit(self, marker):
        result = exchange(self.token, "POST", BASE, self.payload(marker))
        return result.get("uid") if totals_match(result) else None

    def pending(self, row):
        account = self.account()
        entries, count = account.get("pendingRequestsList"), account.get("pendingRequestsCount")
        uid = row["uid"]
        if (not isinstance(entries, list) or type(count) is not int or len(entries) != count
                or any(not isinstance(r, dict) for r in entries) or sum(r.get("uid") == uid for r in entries) != 1):
            return False
        detail = exchange(self.token, "GET", f"{BASE}/{uid}")
        totals = detail.get("totals")
        if not totals_match(totals) or totals.get("uid") != uid:
            return False
        # Digital accounts may return nullable/default properties on top of the submitted fields.
        def normalize(value):
            if isinstance(value, dict):
                return {k: normalize(v) for k, v in value.items() if v is not None and v != ""}
            if isinstance(value, list):
                return [normalize(v) for v in value]
            return value
        details = normalize({k: v for k, v in detail.items() if k not in ("totals", "secElements")})
        evidence = detail.get("secElements")
        if (details != self.payload(row["marker"]) or evidence is not None
                and (not isinstance(evidence, dict) or any(evidence.values()))):
            return False
        return (exact_number(details["items"][0]["quantity"], 1) and exact_number(details["items"][0]["price"], AMOUNT)
                and exact_number(details["payment"][0]["amount"], AMOUNT))

    def finalize(self, uid):
        result = exchange(self.token, "PUT", f"{BASE}/{uid}/confirm", {"total": AMOUNT, "vtotal": 0})
        keys = ("nim", "codeDEFDGI", "qrCode", "counters", "dateTime")
        if (any(not isinstance(result.get(k), str) or not 0 < len(result[k]) <= 2048 or not result[k].strip()
                or not result[k].isprintable() for k in keys) or result["nim"] != self.device
                or result.get("uid") not in (None, uid)):
            return None
        if not re.fullmatch(r"(?:[A-Za-z0-9]{4}-){5}[A-Za-z0-9]{4}", result["codeDEFDGI"]):
            return None
        counts = re.fullmatch(r"([0-9]{1,12})/([0-9]{1,12}) FV", result["counters"])
        if not counts or not 1 <= int(counts[1]) <= int(counts[2]):
            return None
        try:
            if not re.match(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}[T ][0-9]{2}:[0-9]{2}:", result["dateTime"]):
                raise ValueError
            datetime.fromisoformat(result["dateTime"])
        except ValueError:
            try:
                datetime.strptime(result["dateTime"], "%d/%m/%Y %H:%M:%S")
            except ValueError:
                return None
        return {k: result[k] for k in keys}
