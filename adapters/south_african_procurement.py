"""Read a procurement, awards and contracts from a retained Treasury monthly export."""

from datetime import datetime
from decimal import Decimal
import json
import re

from adapters.ocds_archive import unique_fields
from adapters.submission_status import SubmissionStatusError

SOURCE = "https://data.etenders.gov.za/"
NUMBER = r"[0-9]{1,32}"
SELECTOR = re.compile(rf"([0-9]{{8}}\.json):({NUMBER})(?::({NUMBER}))?")
LIMIT = 64 * 1024 * 1024


def published_date(value):
    if value in (None, "0001-01-01T00:00:00Z"):
        return None
    if not isinstance(value, str) or "T" not in value or datetime.fromisoformat(value).tzinfo is None:
        raise ValueError("Invalid Treasury date.")
    return value


def details(record):
    value = record.get("value", {})
    amount, currency = value.get("amount"), value.get("currency")
    if currency is not None and (not isinstance(currency, str) or not re.fullmatch("[A-Z]{3}", currency)):
        raise ValueError("Invalid currency.")
    if amount is not None:
        if (not isinstance(amount, Decimal) or not amount.is_finite() or amount < 0
                or currency is None):
            raise ValueError("Invalid amount.")
        amount = str(amount)
    if not isinstance(record.get("status"), str) or not record["status"]:
        raise ValueError("Missing status.")
    return {"id": record["id"], "status": record["status"], "amount": amount, "currency": currency}


def by_id(entries, kind):
    if not isinstance(entries, list):
        raise ValueError
    records = {}
    for entry in entries:
        key = entry.get("id")
        if not isinstance(key, str) or not re.fullmatch(NUMBER, key):
            raise ValueError
        if key in records and records[key] != entry:
            raise SubmissionStatusError(f"Conflicting entries for this {kind} ID.")
        records[key] = entry
    return records


def contract_details(contract, awards):
    result = details(contract)
    award_id = contract.get("awardID")
    if not isinstance(award_id, str) or not re.fullmatch(NUMBER, award_id):
        raise ValueError
    award = awards.get(award_id)
    comparison = "award_missing"
    if award:
        if result["amount"] is None or award["amount"] is None:
            comparison = "amount_missing"
        elif result["currency"] != award["currency"]:
            comparison = "currency_mismatch"
        else:
            comparison = "match" if Decimal(result["amount"]) == Decimal(award["amount"]) else "mismatch"
    period = contract.get("period", {})
    return {**result, "award_id": award_id, "amount_comparison": comparison,
            "date_signed": published_date(contract.get("dateSigned")),
            "start_date": published_date(period.get("startDate")),
            "end_date": published_date(period.get("endDate")),
            "max_extent_date": published_date(period.get("maxExtentDate"))}


class TreasuryProcurement:
    def __init__(self, directory, references):
        self.directory = directory
        if any(not SELECTOR.fullmatch(value) for value in references.values()):
            raise ValueError("Use monthly-file.json:tender-id[:award-id].")

    def status(self, reference):
        filename, number, award_id = SELECTOR.fullmatch(reference).groups()
        try:
            path = self.directory / filename
            if path.is_symlink() or not path.is_file():
                raise ValueError
            with path.open("rb") as stream:
                raw = stream.read(LIMIT + 1)
            if len(raw) > LIMIT:
                raise ValueError
            package = json.loads(raw, object_pairs_hook=unique_fields, parse_int=Decimal, parse_float=Decimal)
            if (not isinstance(package, dict) or package.get("Version") != "1.1"
                    or package.get("Publisher") != {"Name": "National Treasury (South Africa)", "Uri": SOURCE}
                    or package.get("License") != "https://opendatacommons.org/licenses/pddl/1-0/"
                    or package.get("PublicationPolicy") != SOURCE + "/Home/LearnMore"
                    or not isinstance(package.get("Releases"), list)):
                raise ValueError
            return self.lookup(package["Releases"], filename, number, award_id)
        except (OSError, ValueError, OverflowError, RecursionError, TypeError, AttributeError):
            raise SubmissionStatusError("Invalid Treasury monthly publication.") from None

    def lookup(self, releases, filename, number, award_id):
        ocid = f"ocds-9t57fa-{number}"
        matches = [row for row in releases if row.get("ocid") == ocid or (row.get("tender") or {}).get("id") == number]
        if not matches:
            raise SubmissionStatusError("Procurement not found in this monthly file.")
        row = matches[0]
        if any(candidate != row for candidate in matches[1:]):
            raise SubmissionStatusError("Conflicting releases for this procurement ID.")
        tender = row.get("tender", {})
        if (row.get("tag") != ["compiled"] or row.get("ocid") != ocid or tender.get("id") != number
                or not isinstance(tender.get("status"), str) or not tender["status"]):
            raise ValueError
        awards = {key: details(a) for key, a in by_id(row.get("awards", []), "award").items()}
        contracts = [contract_details(c, awards) for c in by_id(row.get("contracts", []), "contract").values()]
        if award_id and award_id not in awards:
            raise SubmissionStatusError("Award not found for this procurement.")
        period = tender.get("tenderPeriod") or {}
        return {"state": tender["status"], "tender_id": number, "ocid": ocid,
                "submission_start": published_date(period.get("startDate")),
                "submission_deadline": published_date(period.get("endDate")),
                "awards": [a for key, a in awards.items() if not award_id or key == award_id],
                "contracts": [c for c in contracts if not award_id or c["award_id"] == award_id],
                "source": SOURCE + "Home/DownloadFile/?fileName=" + filename}
