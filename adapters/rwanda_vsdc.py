"""Correlate an existing Rwanda VSDC normal-sale exchange with its independently printed receipt."""

from datetime import datetime
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import json
from pathlib import Path
import re

from adapters.submission_status import SubmissionStatusError


KIND = "Rwanda VSDC normal-sale receipt"
STATE = "Normal-sale receipt issued by the VSDC"
SOURCE = "RRA VSDC · retained sale exchange and printed receipt"
DIGEST = r"[0-9a-f]{64}"
REFERENCE = re.compile(rf"({DIGEST})\|({DIGEST})\|({DIGEST})")
NUMBER = re.compile(r"[1-9][0-9]{0,37}")
SDC = re.compile(r"SDC[0-9]{9}")
MRC = re.compile(r"[A-Z0-9]{5}[0-9]{6}")
LIMIT = 1024 * 1024


def distinct_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError
    return result


def money(value):
    if not isinstance(value, (int, str, Decimal)) or isinstance(value, bool) or not re.fullmatch(
            r"[0-9]{1,16}(?:\.[0-9]{1,2})?", str(value)):
        raise ValueError
    return Decimal(value)


def counter(value):
    if type(value) is not int or not NUMBER.fullmatch(str(value)):
        raise ValueError
    return str(value)


class VsdcReceipt:
    def __init__(self, directory, tin, branch):
        self.root = Path(directory).expanduser().resolve()
        if (not directory or not self.root.is_dir() or any((p / ".git").exists() for p in (self.root, *self.root.parents))
                or not re.fullmatch("[0-9]{9}", tin) or not re.fullmatch("[0-9]{2}", branch)):
            raise ValueError("Provide a private receipt directory, the issuer TIN and branch.")
        self.tin, self.branch = tin, branch

    def binding(self, reference):
        if not REFERENCE.fullmatch(reference):
            raise ValueError("Select the SHA-256 digests of the request, response and printed evidence.")
        return sha256(f"rw|test|{self.tin}|{self.branch}|{reference}".encode()).hexdigest()

    def load(self, digest):
        path = self.root / (digest + ".json")
        if path.resolve() != path or not path.is_file():
            raise ValueError
        with path.open("rb") as file:
            raw = file.read(LIMIT + 1)
        if len(raw) > LIMIT or sha256(raw).hexdigest() != digest:
            raise ValueError
        payload = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=distinct_object, parse_float=Decimal)
        if not isinstance(payload, dict):
            raise ValueError
        return payload

    def status(self, reference):
        self.binding(reference)
        try:
            req, res, printed = (self.load(part) for part in reference.split("|"))
            # The response contains device counters, but no echo of the ERP
            # invoice number, seller or total. Read those from the paper.
            invoice = counter(req["invcNo"])
            if (printed["environment"] != "test" or req["tin"] != self.tin or printed["seller_tin"] != self.tin
                    or req["bhfId"] != self.branch or printed["cis_invoice_number"] != invoice
                    or req["salesTyCd"] != "N" or req["rcptTyCd"] != "S" or req["salesSttsCd"] != "02"
                    or type(req["orgInvcNo"]) is not int or req["orgInvcNo"] != 0):
                raise ValueError
            items = req["itemList"]
            total = money(req["totAmt"])
            if (not isinstance(items, list) or not items or type(req["totItemCnt"]) is not int
                    or req["totItemCnt"] != len(items) or total != money(printed["total_rwf"])
                    or total != sum(money(item["totAmt"]) for item in items)):
                raise ValueError
            if res["resultCd"] != "000":
                raise ValueError
            data = res["data"]
            sdc, mrc, internal, signature = (data[k] for k in ("sdcId", "mrcNo", "intrlData", "rcptSign"))
            current, cumulative = counter(data["rcptNo"]), counter(data["totRcptNo"])
            if (not SDC.fullmatch(sdc) or not MRC.fullmatch(mrc) or printed["mrc"] != mrc
                    or not re.fullmatch(r"[A-Z0-9]{26}", internal) or not re.fullmatch(r"[A-Z0-9]{16}", signature)
                    or int(current) > int(cumulative) or printed["receipt_counter"] != f"{current}/{cumulative} NS"):
                raise ValueError
            stamp = data["vsdcRcptPbctDate"]
            if not re.fullmatch(r"[0-9]{14}", stamp):
                raise ValueError
            issued = datetime.strptime(stamp, "%Y%m%d%H%M%S")
            day, clock, qr_sdc, qr_counter, qr_internal, qr_signature = printed["qr_text"].split("#")
            if ((day, clock, qr_sdc, qr_internal, qr_signature)
                    != (issued.strftime("%d%m%Y"), issued.strftime("%H%M%S"), sdc, internal, signature)
                    or qr_counter not in (current, f"{current}/{cumulative}")):
                raise ValueError
        except (OSError, ValueError, TypeError, KeyError, InvalidOperation, RecursionError, OverflowError):
            raise SubmissionStatusError("The saved VSDC exchange and independent printed receipt did not match.") from None
        return {"state": STATE, "source": SOURCE, "environment": "test", "environment_source": "operator-declared",
                "receipt_issued_local": issued.isoformat(), "events": []}
