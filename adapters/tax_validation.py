"""Read a Costa Rican fiscal document or an Egyptian e-invoice batch in TEST."""

import re

from adapters.submission_status import SubmissionStatusError, bearer_token, get_json, path_reference


class HaciendaSandbox:
    def __init__(self, token):
        self.token = bearer_token(token)

    def status(self, reference):
        if not re.fullmatch(r"506[0-9]{47}", reference):
            raise ValueError("Use the 50-digit clave of an issued sandbox comprobante.")
        payload = get_json("api-sandbox.comprobanteselectronicos.go.cr", f"/recepcion/v1/recepcion/{reference}", self.token)
        state = payload.get("ind-estado")
        if payload.get("clave") != reference or state not in ("recibido", "procesando", "aceptado", "rechazado", "error"):
            raise SubmissionStatusError("Expected the validation status of the configured comprobante.")
        return {"state": state, "events": []}


class EtaPreprod:
    def __init__(self, token):
        self.token = bearer_token(token)

    def status(self, reference):
        batch = path_reference(reference)
        path = f"/api/v1.0/documentsubmissions/{batch}?pageNo=1&pageSize=1"
        payload = get_json("api.preprod.invoicing.eta.gov.eg", path, self.token)
        state = payload.get("overallStatus")
        if payload.get("uuid") != reference or not isinstance(state, str):
            raise SubmissionStatusError("Expected the configured ETA submission.")
        state = state.lower()
        if state not in ("in progress", "valid", "partially valid", "invalid"):
            raise SubmissionStatusError("Unknown ETA batch validation status.")
        return {"state": state, "events": []}
