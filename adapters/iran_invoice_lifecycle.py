"""Read the Taxpayer System's invoice lifecycle and its separate Article 6 field."""
from hashlib import sha256
import re

from adapters.iran_invoice_inquiry import DIGEST, load_json
from public_case_watch import IR_LIFECYCLE, IR_LIFECYCLE_SOURCE, IR_LIFECYCLE_URL


TAX_ID = r"[A-Z0-9]{22}"
LIVE = re.compile(rf"live\|prod\|lifecycle\|([A-Z0-9]{{6}})\|({TAX_ID})")
SAVED = re.compile(rf"(specimen|test|prod)\|lifecycle\|([A-Za-z0-9][A-Za-z0-9_-]{{0,48}})\|({TAX_ID})\|({DIGEST})")


def is_lifecycle(reference):
    return reference.startswith(("live|prod|lifecycle|", "specimen|lifecycle|", "test|lifecycle|", "prod|lifecycle|"))


def selection(reference):
    match = LIVE.fullmatch(reference) if reference.startswith("live|") else SAVED.fullmatch(reference)
    if not match:
        raise ValueError("Select the invoice tax ID and an authenticated lookup or a retained lifecycle exchange.")
    return match.groups()


def lifecycle_binding(reference):
    if reference.startswith("live|"):
        caller, tax_id = selection(reference)
        scope = f"live|prod|{caller}"
    else:
        environment, _, tax_id, _ = selection(reference)
        scope = f"retained|{environment}"
    return sha256(f"ir|lifecycle|{scope}|{tax_id}".encode()).hexdigest()


def read_result(rows, tax_id, environment, live=False):
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise ValueError
    matches = []
    for row in rows:
        value = row.get("taxId")
        # The printed ministry specimen has an extra space inside its first quoted ID.
        if isinstance(value, str) and environment == "specimen":
            value = value.strip(" ")
        if value == tax_id:
            matches.append(row)
    if len(matches) != 1 or live and len(rows) != 1:
        raise ValueError
    row = matches[0]
    if row["error"] is not None or row["article6Status"] not in ("EXCEEDED", "NOT_EXCEEDED"):
        raise ValueError
    return {"state": IR_LIFECYCLE[row["invoiceStatus"]], "invoice_status": row["invoiceStatus"],
            "article6_status": row["article6Status"], "source": IR_LIFECYCLE_SOURCE, "source_url": IR_LIFECYCLE_URL,
            "environment": environment, "environment_source": "provider-endpoint" if live else "operator-declared",
            "retrieval": "live" if live else "retained", "events": []}


def saved_status(directory, reference):
    environment, stem, tax_id, digest = selection(reference)
    exchange = load_json(directory, stem + ".json", digest)
    requested = exchange["taxIds"]
    if (exchange["method"] != "GET" or exchange["operation"] != "inquiry-invoice-status"
            or not isinstance(requested, list) or requested.count(tax_id) != 1
            or not all(isinstance(value, str) and re.fullmatch(TAX_ID, value) for value in requested)):
        raise ValueError
    return read_result(exchange["response"], tax_id, environment)
