"""Read the status of an authorized Démarche numérique dossier."""

from contextlib import closing
from datetime import datetime, timezone
from http.client import HTTPException, HTTPSConnection
import json
import re


HOST = "demarche.numerique.gouv.fr"
ENDPOINT = "/api/v2/graphql"
MAX_RESPONSE = 16_384
QUERY = """
query GovApiDossierStatus($number: Int!) {
  dossier(number: $number) {
    state
    dateDepot
    datePassageEnInstruction
    dateTraitement
  }
}
"""
STATES = {
    "en_construction": "Submitted",
    "en_instruction": "Under review",
    "accepte": "Accepted",
    "refuse": "Rejected",
    "sans_suite": "Closed without action",
}
EVENTS = (
    ("dateDepot", "Submitted"),
    ("datePassageEnInstruction", "Under review"),
    ("dateTraitement", "Processed"),
)


class DemarchesNumeriquesError(Exception):
    """The provider did not return an authorized, usable status."""


class DemarchesNumeriques:
    def __init__(self, token: str):
        if not isinstance(token, str) or not re.fullmatch(r"[!-~]+", token.strip()):
            raise ValueError("Configure a Démarche numérique API token.")
        self._token = token.strip()

    def status(self, reference: str) -> dict:
        if not isinstance(reference, str) or not re.fullmatch(r"[0-9]{1,10}", reference.strip()):
            raise ValueError("Enter a valid numeric Démarche numérique dossier number.")
        number = int(reference)
        if not 1 <= number <= 2_147_483_647:
            raise ValueError("Enter a valid numeric Démarche numérique dossier number.")

        body = json.dumps({"query": QUERY, "variables": {"number": number}})
        headers = {"Accept": "application/json", "Content-Type": "application/json",
                   "Authorization": f"Bearer {self._token}"}
        try:
            # http.client connects directly with certificate verification and does not follow redirects.
            with closing(HTTPSConnection(HOST, timeout=15)) as connection:
                connection.request("POST", ENDPOINT, body=body, headers=headers)
                with connection.getresponse() as response:
                    if response.status in (401, 403):
                        raise DemarchesNumeriquesError("The provider denied the dossier status request.")
                    if response.status != 200:
                        raise DemarchesNumeriquesError("The provider could not return the dossier status.")
                    raw = response.read(MAX_RESPONSE + 1)
            if len(raw) > MAX_RESPONSE:
                raise ValueError("Oversized provider response.")
            payload = json.loads(raw)
            data = payload.get("data") if isinstance(payload, dict) and not payload.get("errors") else None
            dossier = data.get("dossier") if isinstance(data, dict) else None
            if not isinstance(dossier, dict):
                raise DemarchesNumeriquesError("The provider did not return an accessible dossier.")
            state = STATES[dossier["state"]]
            milestones = []
            for field, event_type in EVENTS:
                if (raw_timestamp := dossier.get(field)) is None:
                    continue
                timestamp = datetime.fromisoformat(raw_timestamp)
                if timestamp.utcoffset() is None:
                    raise ValueError("Missing time zone.")
                milestones.append((timestamp.astimezone(timezone.utc), event_type))
            events = [{"type": event_type, "timestamp": timestamp.isoformat().replace("+00:00", "Z")}
                      for timestamp, event_type in sorted(milestones, key=lambda milestone: milestone[0])]
            return {"state": state, "events": events}
        except (OSError, HTTPException, ValueError, KeyError, TypeError, OverflowError):
            raise DemarchesNumeriquesError("The provider returned an unavailable or invalid dossier status.") from None
