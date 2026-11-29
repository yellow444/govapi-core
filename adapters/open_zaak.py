"""Read a municipal case's current status from one configured Open Zaak deployment."""

from datetime import datetime, timezone
from http.client import HTTPException, HTTPSConnection
import json
import re
from urllib.parse import urlsplit
from uuid import UUID

from adapters.submission_status import bearer_token


ZAKEN = "/zaken/api/v1/zaken/"
STATUSSEN = "/zaken/api/v1/statussen/"
ZAAKTYPEN = "/catalogi/api/v1/zaaktypen/"
STATUSTYPEN = "/catalogi/api/v1/statustypen/"
DNS_LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
BODY_LIMIT = 1024 * 1024


class OpenZaakError(Exception):
    """The configured deployment could not establish the current case status."""


def canonical_uuid(value):
    if not isinstance(value, str) or str(UUID(value)) != value.lower():
        raise ValueError("Use a canonical case UUID.")
    return value.lower()


class OpenZaak:
    def __init__(self, origin, token):
        parsed = urlsplit(origin)
        host = parsed.hostname or ""
        if (parsed.scheme != "https" or "@" in parsed.netloc or "?" in origin or "#" in origin or parsed.port == 0
                or parsed.path not in ("", "/") or len(host) > 253
                or not re.fullmatch(rf"(?:{DNS_LABEL}\.)+[a-z]{{2,63}}", host)
                or host.endswith(".localhost") or any(c.isspace() for c in origin)):
            raise ValueError("Use the HTTPS origin of your Open Zaak deployment.")
        self.host = host
        self.port = parsed.port or 443
        self.token = bearer_token(token)

    def _id(self, link, collection):
        if not isinstance(link, str):
            raise OpenZaakError("Missing Open Zaak resource link.")
        parsed = urlsplit(link)
        if (parsed.scheme != "https" or parsed.hostname != self.host or parsed.port == 0 or (parsed.port or 443) != self.port
                or "@" in parsed.netloc or "?" in link or "#" in link
                or not parsed.path.startswith(collection) or any(c.isspace() for c in link)):
            raise OpenZaakError("Unexpected Open Zaak resource location.")
        return canonical_uuid(parsed.path[len(collection):].removesuffix("/"))

    def _read(self, collection, identifier):
        connection = HTTPSConnection(self.host, self.port, timeout=10)
        headers = {"Authorization": f"Bearer {self.token}", "Accept": "application/json"}
        if collection == ZAKEN:
            headers["Accept-Crs"] = "EPSG:4326"
        try:
            # Rebuild every path from a validated UUID. http.client does not follow redirects.
            connection.request("GET", collection + identifier, headers=headers)
            with connection.getresponse() as response:
                if response.status != 200:
                    raise OpenZaakError(f"Open Zaak returned HTTP {response.status}.")
                raw = response.read(BODY_LIMIT + 1)
                if len(raw) > BODY_LIMIT:
                    raise OpenZaakError("Oversized Open Zaak response.")
                obj = json.loads(raw)
        except (OSError, HTTPException, ValueError, RecursionError):
            raise OpenZaakError("Could not read an Open Zaak resource.") from None
        finally:
            connection.close()
        if not isinstance(obj, dict) or self._id(obj.get("url"), collection) != identifier:
            raise OpenZaakError("Open Zaak returned an unexpected resource.")
        return obj

    def status(self, reference):
        case_id = canonical_uuid(reference)
        try:
            case = self._read(ZAKEN, case_id)
            if case.get("uuid") != case_id or "status" not in case:
                raise OpenZaakError("Open Zaak returned incomplete case data.")
            if case["status"] is None:
                return {"state": "No current status", "events": []}
            case_type = self._id(case.get("zaaktype"), ZAAKTYPEN)
            status_id = self._id(case["status"], STATUSSEN)
            status = self._read(STATUSSEN, status_id)
            if status.get("uuid") != status_id or self._id(status.get("zaak"), ZAKEN) != case_id:
                raise OpenZaakError("The status belongs to a different case.")
            status_type = self._read(STATUSTYPEN, self._id(status.get("statustype"), STATUSTYPEN))
            if self._id(status_type.get("zaaktype"), ZAAKTYPEN) != case_type:
                raise OpenZaakError("Mismatched Open Zaak status type.")
            label = status_type.get("omschrijving")
            if not isinstance(label, str) or not label.strip() or not label.isprintable() or len(label) > 80:
                raise OpenZaakError("Missing catalog status label.")
            effective = datetime.fromisoformat(status["datumStatusGezet"])
            if effective.tzinfo is None:
                raise OpenZaakError("Missing Open Zaak status time zone.")
            stamp = effective.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
        except (ValueError, KeyError, TypeError, OverflowError):
            raise OpenZaakError("Open Zaak returned an invalid resource or status time.") from None
        return {"state": label.strip(), "events": [{"type": "Status set", "timestamp": stamp}]}
