"""Read one authorized sandbox receipt from USCIS Case Status."""

from http.client import HTTPException, HTTPSConnection
import json
import re
from threading import Lock
from time import monotonic
from urllib.parse import quote, urlencode


HOST = "api-int.uscis.gov"
RECEIPT = re.compile(r"[A-Z]{3}(?:[0-9]{10}|\*[0-9]{9})")
STATUS = re.compile(r"[A-Za-z][A-Za-z0-9 ,.'’():/-]{0,119}")
BODY_LIMIT = 512 * 1024


class UscisError(Exception):
    """USCIS did not return a usable sandbox status."""


def request(method, path, *, headers, body=None):
    connection = HTTPSConnection(HOST, timeout=12)
    try:
        connection.request(method, path, body=body, headers={"Accept": "application/json", **headers})
        with connection.getresponse() as response:
            if response.status != 200:
                raise UscisError(f"USCIS Sandbox returned HTTP {response.status}.")
            raw = response.read(BODY_LIMIT + 1)
            if len(raw) > BODY_LIMIT:
                raise UscisError("USCIS Sandbox returned an oversized response.")
            result = json.loads(raw)
    except (OSError, HTTPException, ValueError):
        raise UscisError("Could not read data from USCIS Sandbox.") from None
    finally:
        connection.close()
    if not isinstance(result, dict):
        raise UscisError("USCIS Sandbox returned an unexpected response.")
    return result


class UscisSandbox:
    def __init__(self, client_id, client_secret):
        if not all(isinstance(value, str) and value.strip() for value in (client_id, client_secret)):
            raise ValueError("Set the USCIS Sandbox client ID and secret.")
        self.client_id = client_id.strip()
        self.client_secret = client_secret.strip()
        self._token = ""
        self._expires_at = 0
        self._lock = Lock()

    def _access_token(self):
        with self._lock:
            if self._expires_at > monotonic():
                return self._token
            body = urlencode({
                "grant_type": "client_credentials",
                "client_id": self.client_id,
                "client_secret": self.client_secret,
            }).encode()
            response = request("POST", "/oauth/accesstoken", body=body,
                               headers={"Content-Type": "application/x-www-form-urlencoded"})
            token = response.get("access_token")
            if not isinstance(token, str) or not re.fullmatch(r"[A-Za-z0-9._~+/=-]+", token):
                raise UscisError("USCIS Sandbox did not issue a usable access token.")
            try:
                lifetime = min(1800, int(response.get("expires_in", 0)))
            except (TypeError, ValueError):
                lifetime = 0
            self._token = token
            self._expires_at = monotonic() + max(0, lifetime - 30)
            return token

    def status(self, reference):
        reference = reference.strip().upper() if isinstance(reference, str) else ""
        if not RECEIPT.fullmatch(reference):
            raise ValueError("Use a 13-character USCIS Sandbox receipt number.")
        payload = request("GET", "/case-status/" + quote(reference, safe=""),
                          headers={"Authorization": f"Bearer {self._access_token()}"})
        case = payload.get("case_status")
        if not isinstance(case, dict) or case.get("receiptNumber") != reference:
            raise UscisError("USCIS Sandbox returned an unexpected case result.")
        label = case.get("current_case_status_text_en")
        if not isinstance(label, str) or not STATUS.fullmatch(label) or RECEIPT.search(label.upper()):
            raise UscisError("USCIS Sandbox did not return a usable case status.")
        return {"state": label, "events": []}
