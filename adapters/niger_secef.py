"""Match a retained SECeF MCF close-sale exchange to independently captured receipt fields."""
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re

from adapters.submission_status import SubmissionStatusError


KIND = "Niger SECeF local MCF receipt"
STATE = "Sale closed by the local MCF"
SOURCE = "Niger SECeF · retained MCF close exchange and receipt"
REFERENCE = re.compile(r"[a-f0-9]{64}\|[a-f0-9]{64}\|[a-f0-9]{64}")
NIM = re.compile(r"[A-Z]{2}[0-9]{8}-[0-9]{1,3}")
NIF = re.compile(r"[A-Za-z0-9-]{2,32}")
# The DGI supplier example shows this STA field after a successful 38h sale close.
# Other device status bit combinations require independent interpretation.
CLOSE_STATUS = bytes.fromhex("C0 80 C0 80 C0 D8")


def checked_frame(raw):
    if not 10 <= len(raw) <= 240 or raw[0] != 1 or raw[-1] != 3 or raw[-6] != 5:
        raise ValueError
    if raw[1] != len(raw) - 6 + 0x20 or raw[2] < 0x20 or raw[3] != 0x38:
        raise ValueError
    total = sum(raw[1:-5]) & 0xffff
    check = bytes(0x30 + ((total >> shift) & 15) for shift in (12, 8, 4, 0))
    if raw[-5:-1] != check:
        raise ValueError
    return raw[2], raw[4:-6]


def parse_close(request, response, printed, issuer, device):
    sent_seq, sent = checked_frame(request)
    received_seq, received = checked_frame(response)
    if sent_seq != received_seq or sent or not received.endswith(b"\x04" + CLOSE_STATUS):
        raise ValueError
    fc, tc, kind, local_time, nim, nif, signature = received[:-7].decode("ascii").split(",")
    if (kind != "FV" or nif != issuer or nim != device or not re.fullmatch(r"[A-Z0-9]{24}", signature)
            or any(not re.fullmatch(r"[1-9][0-9]{0,14}", v) for v in (fc, tc)) or int(fc) > int(tc)):
        raise ValueError
    if not re.fullmatch(r"[0-9]{14}", local_time):
        raise ValueError
    stamp = datetime.strptime(local_time, "%Y%m%d%H%M%S")
    if stamp.strftime("%Y%m%d%H%M%S") != local_time:
        raise ValueError
    expected = {"qr": f"F;{nim};{signature};{nif};{local_time}", "counters": f"{fc}/{tc} {kind}"}
    if printed != expected:
        raise ValueError
    return stamp.isoformat()


def distinct(pairs):
    value = dict(pairs)
    if len(value) != len(pairs):
        raise ValueError
    return value


class NigerMcf:
    def __init__(self, directory, issuer, device, environment):
        self.root = Path(directory).expanduser().resolve()
        if (not directory or not self.root.is_dir() or any((p / ".git").exists() for p in (self.root, *self.root.parents))
                or not NIF.fullmatch(issuer) or not NIM.fullmatch(device) or environment not in ("demo", "test", "prod")):
            raise ValueError("Select a private capture directory, issuer, activated MCF and declared environment.")
        self.issuer, self.device, self.environment = issuer, device, environment

    def binding(self, reference):
        if not REFERENCE.fullmatch(reference):
            raise ValueError("Select three SHA-256 digests for the captured exchange and printed receipt evidence.")
        return sha256(f"ne|{self.environment}|{self.issuer}|{self.device}|{reference}".encode()).hexdigest()

    def read(self, digest, extension, limit):
        path = self.root / (digest + extension)
        if path.resolve() != path or not path.is_file():
            raise ValueError
        with path.open("rb") as file:
            raw = file.read(limit + 1)
        if len(raw) > limit or sha256(raw).hexdigest() != digest:
            raise ValueError
        return raw

    def status(self, reference):
        self.binding(reference)
        try:
            req, res, paper = reference.split("|")
            issued = parse_close(self.read(req, ".bin", 240), self.read(res, ".bin", 240),
                                 json.loads(self.read(paper, ".json", 1024), object_pairs_hook=distinct),
                                 self.issuer, self.device)
        except (OSError, ValueError, TypeError, RecursionError):
            raise SubmissionStatusError("The retained SECeF close and printed sale receipt could not be matched.") from None
        return {"state": STATE, "source": SOURCE, "environment": self.environment,
                "environment_source": "operator-declared", "receipt_issued_local": issued, "events": []}
