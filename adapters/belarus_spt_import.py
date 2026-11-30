"""Read the MNS acknowledgement in a retained SPT import-declaration response."""
import base64
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from adapters.submission_status import SubmissionStatusError


SOURCE = "Belarus MNS · SPT import acknowledgement"
URL = "https://nalog.gov.by/landing-traceability/"
STATE = "MNS portal acknowledged the import declaration"
NS = "{http://mns/edeclaration/xml/letters/traceabilityimport/ver1}"
LIMIT = 256 * 1024
SELECTOR = re.compile(
    r"spt-import\|(specimen|test|prod)\|([A-Za-z0-9][A-Za-z0-9_-]{0,48})\|"
    r"([0-9]{9})\|([1-9][0-9]{0,19})\|([a-f0-9]{64})"
)


def selector(reference):
    match = SELECTOR.fullmatch(reference)
    if not match:
        raise ValueError("Select the environment, file stem, taxpayer, assigned record and original SHA-256.")
    return match.groups()


def binding(reference):
    selector(reference)
    return sha256(("by|" + reference).encode()).hexdigest()


def unique_fields(pairs):
    mapping = dict(pairs)
    if len(mapping) != len(pairs):
        raise ValueError
    return mapping


def receipt_time(raw, taxpayer, record):
    envelope = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_fields)
    result_code = envelope["Result"]["ResultCode"]
    if (type(result_code) is not int or result_code != 0
            or str(envelope["StatusCode"]) != "6" or str(envelope["RecordId"]) != record):
        raise ValueError
    reply = envelope["DocumentReply"]
    stamp = reply["DocumentReplyDateTime"]
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}", stamp):
        raise ValueError
    datetime.strptime(stamp, "%Y-%m-%d %H:%M:%S")
    xml = base64.b64decode(reply["Reply"], validate=True).decode("utf-8-sig")
    if "<!DOCTYPE" in xml.upper() or "\x00" in xml:
        raise ValueError
    root = ET.fromstring(xml)
    if root.tag != NS + "ServerResponse" or len(root) != 1 or root[0].tag != NS + "ResponseInfo":
        raise ValueError
    info = root[0]
    # The field table uses UNP and uppercase type. Its XML example uses unp and mixed case.
    taxpayers = [info.attrib[k] for k in ("UNP", "unp") if k in info.attrib]
    if (len(info) or info.get("type") not in {"LetterTraceabilityImport", "LETTERTRACEABILITYIMPORT"}
            or taxpayers != [taxpayer] or info.get("StatusCode") != "6"
            or info.get("RecordId") != record or info.get("DocumentReplyDateTime") != stamp):
        raise ValueError
    return stamp


class ImportReceipt:
    def __init__(self, directory):
        if not directory:
            raise ValueError("Set GOVAPI_BY_SPT_DIR to the private directory of saved import receipts.")
        self.root = Path(directory).expanduser().resolve()
        if not self.root.is_dir() or any((p / ".git").exists() for p in (self.root, *self.root.parents)):
            raise ValueError("Keep the original SPT response in a private directory outside Git.")

    def status(self, reference):
        env, stem, taxpayer, record, digest = selector(reference)
        try:
            path = self.root / (stem + ".json")
            if not path.is_file() or path.resolve() != path:
                raise ValueError
            with path.open("rb") as stream:
                raw = stream.read(LIMIT + 1)
            if len(raw) > LIMIT or sha256(raw).hexdigest() != digest:
                raise ValueError
            stamp = receipt_time(raw, taxpayer, record)
        except (ValueError, KeyError, TypeError, ET.ParseError, OSError, RecursionError):
            raise SubmissionStatusError("The saved SPT acknowledgement did not match the selected import record.") from None
        return {"state": STATE, "source": SOURCE, "source_url": URL, "environment": env,
                "environment_source": "operator-declared", "receipt_time_local": stamp,
                "retrieval": "retained", "events": []}
