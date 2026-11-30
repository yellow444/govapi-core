"""Read a historical award through its exact bid and legal supplier in one retained KG release."""

from datetime import datetime
from hashlib import sha256
from pathlib import Path
import re

from adapters.ocds_archive import pinned_release
from adapters.submission_status import SubmissionStatusError
from public_case_watch import KG_AWARD, KG_SOURCE


LIMIT = 8 * 1024 * 1024
FAIL = "No unique matching active award, valid bid and legal supplier in this archived procurement."
ID = re.compile(r"[1-9][0-9]{0,17}")
STAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?"
                   r"(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])")


def selector(reference):
    fields = reference.split("|")
    if len(fields) != 7:
        raise ValueError("Select the release digest, OCID, tender, award, bid, party ID and legal name.")
    digest, ocid, tender, award, bid, party, name = fields
    if (not re.fullmatch(r"[0-9a-f]{64}", digest) or ocid != f"ocds-h7i0z4-{tender}"
            or not all(ID.fullmatch(v) for v in (tender, award, bid))
            or not re.fullmatch(r"KG-INN-[0-9]{14}", party) or not 1 <= len(name) <= 400
            or not name.isprintable() or name != name.strip()):
        raise ValueError("Use the exact archived Kyrgyz tender, award, bid and supplier identity.")
    return fields


def binding(reference):
    selector(reference)
    return sha256(f"kg|{reference}".encode()).hexdigest()


def exact(rows, key):
    if not isinstance(rows, list):
        raise ValueError
    matches = [row for row in rows if isinstance(row, dict) and type(row.get("id")) is type(key) and row["id"] == key]
    if len(matches) != 1:
        raise ValueError
    return matches[0]


def stamp(value):
    if not isinstance(value, str) or not STAMP.fullmatch(value):
        raise ValueError
    return datetime.fromisoformat(value)


def read_release(release, fields):
    _, ocid, tender, award_id, bid_id, party_id, name = fields
    try:
        if (release["ocid"] != ocid or release["tag"] != ["compiled"] or release["initiationType"] != "tender"
                or type(release["tender"]["id"]) is not int or release["tender"]["id"] != int(tender)):
            raise ValueError
        award = exact(release["awards"], int(award_id))
        bid = exact(release["bids"]["details"], bid_id)
        if (award["status"] != "active" or award["relatedBid"] != bid_id or bid["status"] != "valid"
                or not isinstance(bid["tenderers"], list) or len(bid["tenderers"]) != 1
                or bid["tenderers"][0]["id"] != party_id):
            raise ValueError
        # The KG archive records the party via the bid, rather than an award supplier array.
        party = exact(release["parties"], party_id)
        identity = party["identifier"]
        roles = party["roles"]
        if (not isinstance(roles, list) or "supplier" not in roles or "tenderer" not in roles
                or identity["scheme"] != "KG-INN" or identity["id"] != party_id.removeprefix("KG-INN-")
                or identity["legalName"] != name or award.get("suppliers") not in (None, [])):
            raise ValueError
        compiled, awarded = stamp(release["date"]), stamp(award["date"])
        edition = compiled.date().isoformat()
        if not "2022-01-01" <= edition <= "2022-09-30" or awarded > compiled:
            raise ValueError
    except (ValueError, TypeError, KeyError, IndexError, OverflowError):
        raise SubmissionStatusError(FAIL) from None
    return {"state": KG_AWARD, "source": KG_SOURCE, "award_date": awarded.date().isoformat(),
            "compiled_release_date": edition, "retrieval": "operator-saved", "events": []}


class KyrgyzAward:
    def __init__(self, directory):
        self.directory = Path(directory).resolve()
        if self.directory.is_relative_to(Path(__file__).resolve().parents[1]) or not self.directory.is_dir():
            raise ValueError("Set GOVAPI_KG_AWARD_DIR to a private directory outside Core.")

    def status(self, reference):
        fields = selector(reference)
        release = pinned_release(self.directory, fields[0], LIMIT)
        return read_release(release, fields)
