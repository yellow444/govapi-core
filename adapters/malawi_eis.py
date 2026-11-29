"""Read one saved Malawi EIS lookup response without contacting MRA."""

import json
from pathlib import Path

from adapters.submission_status import SubmissionStatusError
from govapi_mcp.contracts import LOCAL_REFERENCE


BODY_LIMIT = 256 * 1024


def normalize_lookup_response(payload, requested_invoice):
    """Validate one saved response and return Core's minimal projection."""
    if (not isinstance(payload, dict) or type(payload.get("statusCode")) is not int
            or payload["statusCode"] != 200 or payload.get("errors") not in (None, [])):
        raise SubmissionStatusError("The saved Malawi invoice record was not successful.")
    data = payload.get("data")
    header = data.get("invoiceHeader") if isinstance(data, dict) else None
    if not isinstance(header, dict) or header.get("invoiceNumber") != requested_invoice:
        raise SubmissionStatusError("The saved Malawi invoice does not match the requested record.")
    return {"state": "Invoice record present", "events": []}


class MalawiInvoiceLookup:
    """Read a raw MRA response saved by the operator in an external directory."""

    def __init__(self, response_dir):
        root = Path(response_dir).expanduser().resolve()
        if root.is_relative_to(Path(__file__).resolve().parents[1]) or not root.is_dir():
            raise ValueError("Set GOVAPI_MW_STATUS_DIR to an existing external response directory.")
        self.root = root

    def status(self, reference, alias):
        if not LOCAL_REFERENCE.fullmatch(alias) or not reference or not reference.isprintable():
            raise ValueError("Use the local alias and the original invoice number.")
        path = (self.root / f"mw-{alias}.json").resolve()
        if path.parent != self.root:
            raise ValueError("The Malawi response reference must stay inside the external response directory.")
        try:
            with path.open("rb") as source:
                raw = source.read(BODY_LIMIT + 1)
            if len(raw) > BODY_LIMIT:
                raise SubmissionStatusError("The saved Malawi response was oversized.")
            payload = json.loads(raw.decode("utf-8-sig"))
            return normalize_lookup_response(payload, reference)
        except SubmissionStatusError:
            raise
        except (OSError, ValueError, UnicodeError, RecursionError):
            raise SubmissionStatusError("Could not read the saved Malawi invoice record.") from None
