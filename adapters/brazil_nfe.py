"""Read one operator-saved Brazilian NF-e protocol response."""

from pathlib import Path
import re
import xml.etree.ElementTree as ET

from adapters.submission_status import SubmissionStatusError


KEY = re.compile(r"[0-9]{44}")
BODY_LIMIT = 512 * 1024
NS = "http://www.portalfiscal.inf.br/nfe"
STATES = {"100": "NF-e authorized", "101": "NF-e cancellation registered"}


def normalize_protocol_response(raw, requested_key):
    if not isinstance(requested_key, str) or not KEY.fullmatch(requested_key):
        raise ValueError("Use the 44-digit NF-e access key from the operator's record.")
    if not isinstance(raw, (bytes, bytearray)) or len(raw) > BODY_LIMIT:
        raise SubmissionStatusError("The saved NF-e response is unavailable.")
    if b"\x00" in raw or b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
        raise SubmissionStatusError("The saved NF-e response contains a forbidden declaration.")
    try:
        root = ET.fromstring(raw)
        if root.tag != f"{{{NS}}}retConsSitNFe":
            raise SubmissionStatusError("The saved NF-e response has an unexpected root.")
        ch_nodes = [child for child in root if child.tag == f"{{{NS}}}chNFe"]
        stat_nodes = [child for child in root if child.tag == f"{{{NS}}}cStat"]
        if len(ch_nodes) != 1 or len(stat_nodes) != 1:
            raise SubmissionStatusError("The saved NF-e response has duplicate or missing top-level fields.")
        values = {"chNFe": (ch_nodes[0].text or "").strip(), "cStat": (stat_nodes[0].text or "").strip()}
    except (ET.ParseError, UnicodeError):
        raise SubmissionStatusError("The saved NF-e response is unavailable.") from None
    if values.get("chNFe") != requested_key:
        raise SubmissionStatusError("The saved NF-e response does not match the requested access key.")
    state = STATES.get(values.get("cStat"))
    if state is None:
        raise SubmissionStatusError("The saved NF-e response has an unsupported result code.")
    return {"state": state, "events": []}


class BrazilNfeProtocolReader:
    """Read one raw NfeConsultaProtocolo response from an external directory."""

    def __init__(self, response_dir):
        root = Path(response_dir).expanduser().resolve()
        if not root.is_dir() or root.is_relative_to(Path(__file__).resolve().parents[1]):
            raise ValueError("Set the Brazil response directory outside the checkout.")
        self.root = root

    def status(self, reference):
        if not KEY.fullmatch(reference or ""):
            raise ValueError("Use the 44-digit NF-e access key from the operator's record.")
        path = (self.root / f"{reference}.xml").resolve()
        if path.parent != self.root:
            raise ValueError("The NF-e reference must stay inside the external response directory.")
        try:
            with path.open("rb") as source:
                return normalize_protocol_response(source.read(BODY_LIMIT + 1), reference)
        except SubmissionStatusError:
            raise
        except (OSError, ValueError):
            raise SubmissionStatusError("Could not read the saved NF-e response.") from None
