"""Read one operator-saved DIAN ApplicationResponse."""

from pathlib import Path
import re
import xml.etree.ElementTree as ET

from adapters.submission_status import SubmissionStatusError


CUFE = re.compile(r"[0-9A-Fa-f]{96}")
BODY_LIMIT = 512 * 1024
UBL = "urn:oasis:names:specification:ubl:schema:xsd:ApplicationResponse-2"
CAC = "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
CBC = "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2"
STATES = {"02": "DIAN document validated", "04": "DIAN document rejected"}


def normalize_application_response(raw, requested_cufe):
    if not isinstance(requested_cufe, str) or not CUFE.fullmatch(requested_cufe):
        raise ValueError("Use the 96-character CUFE from the operator's invoice record.")
    if not isinstance(raw, (bytes, bytearray)) or len(raw) > BODY_LIMIT:
        raise SubmissionStatusError("The saved DIAN response is unavailable.")
    if b"\x00" in raw or b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
        raise SubmissionStatusError("The saved DIAN response contains a forbidden declaration.")
    try:
        root = ET.fromstring(raw)
        if root.tag != f"{{{UBL}}}ApplicationResponse":
            raise SubmissionStatusError("The saved DIAN response has an unexpected root.")
        documents = [child for child in root if child.tag == f"{{{CAC}}}DocumentResponse"]
        if len(documents) != 1:
            raise SubmissionStatusError("The saved DIAN response has duplicate or missing document responses.")
        responses = [child for child in documents[0] if child.tag == f"{{{CAC}}}Response"]
        references = [child for child in documents[0] if child.tag == f"{{{CAC}}}DocumentReference"]
        if len(responses) != 1 or len(references) != 1:
            raise SubmissionStatusError("The saved DIAN response has duplicate or missing correlation groups.")
        codes = [child for child in responses[0] if child.tag == f"{{{CBC}}}ResponseCode"]
        uuids = [child for child in references[0] if child.tag == f"{{{CBC}}}UUID"]
        if len(codes) != 1 or len(uuids) != 1:
            raise SubmissionStatusError("The saved DIAN response has duplicate or missing code or CUFE.")
        if uuids[0].get("schemeName", "CUFE-SHA384").upper() != "CUFE-SHA384":
            raise SubmissionStatusError("Expected a CUFE invoice reference in the DIAN response.")
        values = {"UUID": (uuids[0].text or "").strip(), "ResponseCode": (codes[0].text or "").strip()}
    except (ET.ParseError, UnicodeError):
        raise SubmissionStatusError("The saved DIAN response is unavailable.") from None
    if values["UUID"].lower() != requested_cufe.lower():
        raise SubmissionStatusError("The saved DIAN response does not match the requested CUFE.")
    state = STATES.get(values.get("ResponseCode"))
    if state is None:
        raise SubmissionStatusError("The saved DIAN response has an unsupported result code.")
    return {"state": state, "events": []}


class DianApplicationResponseReader:
    """Read one raw DIAN response from an external directory."""

    def __init__(self, response_dir):
        root = Path(response_dir).expanduser().resolve()
        if not root.is_dir() or root.is_relative_to(Path(__file__).resolve().parents[1]):
            raise ValueError("Set the Colombia response directory outside the checkout.")
        self.root = root

    def status(self, reference):
        if not CUFE.fullmatch(reference or ""):
            raise ValueError("Use the 96-character CUFE from the operator's invoice record.")
        path = (self.root / f"{reference}.xml").resolve()
        if path.parent != self.root:
            raise ValueError("The CUFE reference must stay inside the external response directory.")
        try:
            with path.open("rb") as source:
                return normalize_application_response(source.read(BODY_LIMIT + 1), reference)
        except SubmissionStatusError:
            raise
        except (OSError, ValueError):
            raise SubmissionStatusError("Could not read the saved DIAN response.") from None
