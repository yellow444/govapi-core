"""Read one supplier from the PPRC's nonstandard award array in a pinned OCP archive."""

from datetime import datetime
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import gzip
import json
import re
import zlib

from adapters.submission_status import SubmissionStatusError
from public_case_watch import KOSOVO_AWARD, KOSOVO_SOURCE


MAX_COMPRESSED = 12 * 1024 * 1024
MAX_DATA = 64 * 1024 * 1024
MAX_LINE = 512 * 1024
UUID = re.compile(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}")
FAIL = "The selected Kosovo archive did not match one dated supplier award record."


def selector(reference):
    parts = reference.split("|")
    if len(parts) != 6:
        raise ValueError("Select the archive digest, OCID, tender number, award UID, supplier UID and legal name.")
    digest, ocid, tender, award, supplier, name = parts
    if (not re.fullmatch(r"[a-f0-9]{64}", digest) or not re.fullmatch(r"ocds-uhzcmx-[A-Za-z0-9._-]{1,150}", ocid)
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]{1,130}", tender)
            or not UUID.fullmatch(award) or not UUID.fullmatch(supplier)
            or not 1 <= len(name) <= 400 or not name.isprintable() or name != name.strip()):
        raise ValueError("Choose the exact PPRC release, award and named supplier in the selected archive.")
    return parts


def binding(reference):
    selector(reference)
    return sha256(f"xk|{reference}".encode()).hexdigest()


def unique_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate JSON field.")
    return result


def award_date(release, tender, award_id, supplier_id, name):
    awards = release.get("award")
    if (not isinstance(release.get("tender"), dict) or release["tender"].get("id") != tender or not isinstance(awards, list)):
        raise SubmissionStatusError(FAIL)
    found = [a for a in awards if isinstance(a, dict) and a.get("uID") == award_id]
    if len(found) != 1 or found[0].get("tenderNumber") != tender:
        raise SubmissionStatusError(FAIL)
    award = found[0]
    suppliers = award.get("suppliers")
    if (award.get("awardStatus") != {} or not isinstance(suppliers, list) or len(suppliers) != 1
            or not isinstance(suppliers[0], dict)):
        raise SubmissionStatusError(FAIL)
    party = suppliers[0].get("party")
    if not isinstance(party, dict) or party.get("uID") != supplier_id or party.get("name") != name:
        raise SubmissionStatusError(FAIL)
    identity = party.get("identity")
    if not isinstance(identity, dict) or identity.get("orgSchema") != "XK" or identity.get("legalName") != name:
        raise SubmissionStatusError(FAIL)
    stamp = award.get("date")
    if not isinstance(stamp, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?", stamp):
        raise SubmissionStatusError(FAIL)
    return datetime.fromisoformat(stamp).date().isoformat()


def read_original(raw, fields):
    _, ocid, tender, award, supplier, name = fields
    matched = None
    total = 0
    try:
        with gzip.GzipFile(fileobj=BytesIO(raw)) as stream:
            while line := stream.readline(MAX_LINE + 1):
                total += len(line)
                if total > MAX_DATA or len(line) > MAX_LINE:
                    raise SubmissionStatusError("Choose an individual annual edition within the size limits.")
                release = json.loads(line, object_pairs_hook=unique_fields)
                if not isinstance(release, dict):
                    raise ValueError
                if release.get("ocid") == ocid:
                    if matched is not None:
                        raise SubmissionStatusError(FAIL)
                    matched = award_date(release, tender, award, supplier, name)
    except (ValueError, OSError, EOFError, RecursionError, OverflowError, zlib.error):
        raise SubmissionStatusError(FAIL) from None
    if matched is None:
        raise SubmissionStatusError(FAIL)
    return {"state": KOSOVO_AWARD, "source": KOSOVO_SOURCE, "award_date": matched, "events": []}


class KosovoAward:
    def __init__(self, directory):
        self.directory = Path(directory).resolve()
        if self.directory.is_relative_to(Path(__file__).resolve().parents[1]) or not self.directory.is_dir():
            raise ValueError("Set GOVAPI_XK_AWARD_DIR to a private directory outside the Core repository.")

    def status(self, reference):
        fields = selector(reference)
        path = (self.directory / f"{fields[0]}.jsonl.gz").resolve()
        if path.parent != self.directory or not path.is_file():
            raise SubmissionStatusError("The selected PPRC annual archive is unavailable.")
        try:
            with path.open("rb") as file:
                raw = file.read(MAX_COMPRESSED + 1)
        except OSError:
            raise SubmissionStatusError("The selected PPRC annual archive is unavailable.") from None
        if len(raw) > MAX_COMPRESSED or sha256(raw).hexdigest() != fields[0]:
            raise SubmissionStatusError("The selected annual PPRC file does not match the archive digest.")
        return read_original(raw, fields)
