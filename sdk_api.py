"""Versioned read-only view over explicitly supported public adapters and Bell exports."""

from collections import OrderedDict
from datetime import datetime, timezone
from hashlib import sha256
import hmac
import re
import secrets
from threading import Lock
from time import monotonic
from urllib.parse import parse_qs

from adapters.public_cases import PublicCaseError
from adapters.submission_status import SubmissionStatusError
from public_case_watch import PUBLIC_STATES, status_code


SERVICES = {
    "au": ("nsw-development-application", "NSW development application", "NSW Planning Portal"),
    "nz": ("canterbury-resource-consent", "Canterbury resource consent", "Environment Canterbury"),
}


class Problem(Exception):
    def __init__(self, status, code):
        self.status = status
        self.code = code

    def document(self):
        return {
            "type": f"urn:govapi:problem:{self.code}",
            "title": self.code.replace("_", " ").capitalize(),
            "status": self.status,
            "code": self.code,
            "retryable": self.status in (429, 503),
        }


class ReadAPI:
    def __init__(self):
        self.secret = secrets.token_bytes(32)
        self.pages = OrderedDict()
        self.lock = Lock()

    def read(self, server, url):
        parts = url.path.split("/")
        if parts[2] != "v1":
            raise Problem(404, "unsupported_api_version")
        operation = parts[3] if len(parts) > 3 else ""
        allowed = {"capabilities": {"country"}, "status": set(), "observations": {"limit", "cursor"}}
        if operation not in allowed or len(parts) != (4 if operation == "capabilities" else 7):
            raise Problem(404, "unknown_service")
        try:
            values = parse_qs(url.query, keep_blank_values=True, max_num_fields=4)
        except ValueError:
            raise Problem(400, "invalid_argument") from None
        if values.keys() - allowed[operation] or any(len(value) != 1 for value in values.values()):
            raise Problem(400, "invalid_argument")
        params = {name: value[0] for name, value in values.items()}
        providers = server.provider_statuses.providers
        archives = server.bell_exports
        if operation == "capabilities":
            country_filter = params.get("country")
            if country_filter is not None and not re.fullmatch(r"[a-z]{2}", country_filter):
                raise Problem(400, "invalid_argument")
            return {"api_version": "1", "services": [
                {"country": country, "service_id": service_id, "display_name": label,
                 "status": "available" if country in providers and providers[country][3] else "not_configured",
                 "observations": "available" if country in archives else "not_configured"}
                for country, (service_id, label, _) in SERVICES.items()
                if country in providers and country_filter in (None, country)
            ]}

        country, service_id, alias = parts[4:]
        if not re.fullmatch(r"[a-z]{2}", country) or not re.fullmatch(r"[a-z0-9-]{1,64}", service_id):
            raise Problem(400, "invalid_argument")
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,31}", alias):
            raise Problem(400, "invalid_alias")
        if country not in SERVICES or service_id != SERVICES[country][0]:
            raise Problem(404, "unknown_service")
        ref = {"country": country, "service_id": service_id, "alias": alias}
        result = {"api_version": "1", "ref": ref}
        source = {"id": service_id, "name": SERVICES[country][2], "evidence_mode": "public_read"}
        provider = providers.get(country)
        if operation == "status":
            if not provider or not provider[3]:
                raise Problem(409, "service_not_configured")
            if alias not in provider[3]:
                raise Problem(404, "unknown_alias")
            try:
                status = provider[0].status(provider[3][alias].strip()).get("state")
            except PublicCaseError as error:
                raise Problem(error.status, error.code) from None
            except ValueError:
                raise Problem(409, "service_not_configured") from None
            except SubmissionStatusError:
                raise Problem(502, "upstream_invalid_response") from None
            if not isinstance(status, str) or not status.strip():
                raise Problem(422, "status_unavailable")
            return {**result, "source": source, "value": {"code": status_code(status) or None, "label": status},
                    "read_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                    "source_event_time": None}

        raw_limit = params.get("limit", "25")
        if not re.fullmatch(r"[1-9]|1[0-9]|2[0-5]", raw_limit):
            raise Problem(400, "invalid_argument")
        limit = int(raw_limit)
        if country not in archives:
            raise Problem(409, "archive_not_configured")
        if not provider or alias not in provider[3]:
            raise Problem(404, "unknown_alias")
        scope = (country, service_id, alias, limit)
        token = params.get("cursor")
        if token is not None:
            items, offset = self.resume(token, scope)
            key = token.split(".")[0]
        else:
            items = self.observations(archives[country], country, alias, source)
            offset = 0
            key = secrets.token_hex(16)
            if len(items) > limit:
                with self.lock:
                    self.pages[key] = (monotonic() + 300, items)
                    if len(self.pages) > 128:
                        self.pages.popitem(last=False)
        end = offset + limit
        return {**result, "items": items[offset:end],
                "next_cursor": self.cursor(key, end, scope) if end < len(items) else None}

    @staticmethod
    def observations(archive, country, alias, source):
        try:
            feed = archive.read()
            if feed["country"] != country or feed["environment"] != "prod":
                raise ValueError
            result = []
            for item in feed["items"]:
                kind, item_alias, code = item["id"].split(":")
                if kind != "watch":
                    raise ValueError
                if item_alias == alias:
                    opaque = sha256(f"{country}:{item['id']}".encode()).hexdigest()
                    result.append({"id": opaque, "subject_kind": "status", "source": source,
                                   "value": {"code": code, "label": PUBLIC_STATES[country][code]},
                                   "source_event_time": None,
                                   "first_observed_at": item["received_at"].replace("+00:00", "Z")})
            return result
        except (ValueError, KeyError, TypeError, OSError, OverflowError):
            raise Problem(503, "upstream_unavailable") from None

    def cursor(self, key, offset, scope):
        message = f"{key}.{offset}"
        signature = hmac.new(self.secret, repr((message, scope)).encode(), sha256).hexdigest()
        return f"{message}.{signature}"

    def resume(self, token, scope):
        if not re.fullmatch(r"[a-f0-9]{32}\.[1-9][0-9]{0,6}\.[a-f0-9]{64}", token):
            raise Problem(400, "invalid_cursor")
        key, index, _ = token.split(".")
        offset = int(index)
        if not hmac.compare_digest(token, self.cursor(key, offset, scope)):
            raise Problem(400, "invalid_cursor")
        with self.lock:
            entry = self.pages.get(key)
            if entry is None or monotonic() >= entry[0]:
                self.pages.pop(key, None)
                raise Problem(410, "cursor_expired")
            return entry[1], offset
