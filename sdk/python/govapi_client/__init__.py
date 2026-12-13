"""Typed synchronous client for the GovAPI Core v1 read API."""

from dataclasses import dataclass
from datetime import datetime
from email.utils import parsedate_to_datetime
import json
from math import isfinite
import re
from time import monotonic
from typing import Literal
from urllib.parse import quote

import httpx

__all__ = [
    "Client", "Reference", "Capabilities", "ServiceCapability", "Source", "SourceStatus",
    "SourceTime", "StatusResult", "Observation", "ObservationPage", "SDKError",
    "ProtocolError", "TransportError", "TimeoutError", "IncompatibleVersionError", "GovAPIError",
]


@dataclass(frozen=True)
class Reference:
    country: str
    service_id: str
    alias: str


@dataclass(frozen=True)
class ServiceCapability:
    country: str
    service_id: str
    display_name: str
    status: Literal["available", "not_configured", "unsupported"]
    observations: Literal["available", "not_configured", "unsupported"]


@dataclass(frozen=True)
class Capabilities:
    api_version: str
    services: tuple[ServiceCapability, ...]


@dataclass(frozen=True)
class Source:
    id: str
    name: str
    evidence_mode: Literal["public_read", "authorised_read", "retained_original", "local_fixture"]


@dataclass(frozen=True)
class SourceStatus:
    code: str | None
    label: str | None


@dataclass(frozen=True)
class SourceTime:
    precision: Literal["date", "local_datetime", "instant"]
    value: str


@dataclass(frozen=True)
class StatusResult:
    api_version: str
    ref: Reference
    source: Source
    value: SourceStatus
    read_at: datetime
    source_event_time: SourceTime | None


@dataclass(frozen=True)
class Observation:
    id: str
    subject_kind: Literal["status", "provider_notice", "transport_acknowledgement", "filing_receipt"]
    source: Source
    value: SourceStatus | None
    source_event_time: SourceTime | None
    first_observed_at: datetime


@dataclass(frozen=True)
class ObservationPage:
    api_version: str
    ref: Reference
    items: tuple[Observation, ...]
    next_cursor: str | None


class SDKError(Exception):
    """Base class for service, transport and protocol failures."""


class TransportError(SDKError):
    pass


class TimeoutError(TransportError):
    pass


class ProtocolError(SDKError):
    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


class IncompatibleVersionError(ProtocolError):
    def __init__(self, status, *, api_version=None, problem=None):
        super().__init__("The server does not support GovAPI API v1.", status)
        self.api_version = api_version
        self.problem = problem


class GovAPIError(SDKError):
    def __init__(self, status, code, title, retryable, *, request_id=None, retry_after=None):
        super().__init__(f"GovAPI HTTP {status} ({code})")
        self.status = status
        self.code = code
        self.title = title
        self.retryable = retryable
        self.request_id = request_id
        self.retry_after = retry_after


def _fields(obj, **types):
    if not isinstance(obj, dict):
        raise ValueError
    return tuple(_field(obj, key, expected) for key, expected in types.items())


def _field(obj, key, expected):
    value = obj[key]
    if type(value) not in (expected if isinstance(expected, tuple) else (expected,)):
        raise ValueError
    return value


def _choice(value, choices):
    if value not in choices:
        raise ValueError
    return value


def _reference(obj):
    return Reference(*_fields(obj, country=str, service_id=str, alias=str))


def _source(obj):
    identifier, name, mode = _fields(obj, id=str, name=str, evidence_mode=str)
    return Source(identifier, name, _choice(mode, ("public_read", "authorised_read", "retained_original", "local_fixture")))


def _status(obj):
    code, label = _fields(obj, code=(str, type(None)), label=(str, type(None)))
    if not (code or label):
        raise ValueError
    return SourceStatus(code, label)


def _time(obj):
    if obj is None:
        return None
    precision, value = _fields(obj, precision=str, value=str)
    patterns = {
        "date": r"\d{4}-\d{2}-\d{2}",
        "local_datetime": r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?",
        "instant": r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})",
    }
    if precision not in patterns or not re.fullmatch(patterns[precision], value, re.ASCII):
        raise ValueError
    datetime.fromisoformat(value)
    return SourceTime(precision, value)


def _utc(value):
    if not value.endswith("Z"):
        raise ValueError
    _time({"precision": "instant", "value": value})
    return datetime.fromisoformat(value)


def _observation(obj):
    identifier, kind, source, status, event, observed = _fields(
        obj, id=str, subject_kind=str, source=dict, value=(dict, type(None)),
        source_event_time=(dict, type(None)), first_observed_at=str)
    _choice(kind, ("status", "provider_notice", "transport_acknowledgement", "filing_receipt"))
    if kind == "status" and status is None:
        raise ValueError
    return Observation(identifier, kind, _source(source), _status(status) if status is not None else None,
                       _time(event), _utc(observed))


def _retry_after(value):
    if not value:
        return None
    if re.fullmatch(r"[0-9]{1,15}", value):
        return int(value)
    try:
        date = parsedate_to_datetime(value)
        return date if date.tzinfo else None
    except (ValueError, TypeError, OverflowError):
        return None


def _problem(body, status, retry_after):
    kind, title, reported_status, code, retryable = _fields(
        body, type=str, title=str, status=int, code=str, retryable=bool)
    if not code or not title or status != reported_status or kind != f"urn:govapi:problem:{code}":
        raise ValueError
    request_id = _field(body, "request_id", str) if "request_id" in body else None
    return GovAPIError(status, code, title, retryable, request_id=request_id, retry_after=_retry_after(retry_after))


def _positive_timeout(value):
    if not isfinite(value) or value <= 0:
        raise ValueError("timeout must be positive and finite")
    return value


class Client:
    """Close the client after use, or use it as a context manager."""

    def __init__(self, base_url="http://127.0.0.1:8765", *, timeout=10.0, transport=None):
        url = httpx.URL(base_url)
        if url.scheme not in ("http", "https") or not url.host or url.userinfo or url.query or url.fragment:
            raise ValueError("base_url must be an HTTP(S) URL without credentials, query, or fragment")
        self._base = str(url).rstrip("/")
        self._timeout = _positive_timeout(timeout)
        self._http = httpx.Client(transport=transport, follow_redirects=False, trust_env=False)

    def close(self):
        self._http.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def list_capabilities(self, *, country: str | None = None, timeout: float | None = None) -> Capabilities:
        def decode(body):
            (services,) = _fields(body, services=list)
            states = ("available", "not_configured", "unsupported")
            result = []
            for item in services:
                country, service, name, status, observations = _fields(
                    item, country=str, service_id=str, display_name=str, status=str, observations=str)
                result.append(ServiceCapability(country, service, name, _choice(status, states), _choice(observations, states)))
            return Capabilities("1", tuple(result))

        return self._get("capabilities", {} if country is None else {"country": country}, timeout, decode)

    def get_status(self, ref: Reference, *, timeout: float | None = None) -> StatusResult:
        def decode(body):
            wire_ref, source, value, read_at, event = _fields(
                body, ref=dict, source=dict, value=dict, read_at=str, source_event_time=(dict, type(None)))
            if _reference(wire_ref) != ref:
                raise ValueError
            return StatusResult("1", ref, _source(source), _status(value), _utc(read_at), _time(event))

        return self._get(_path("status", ref), {}, timeout, decode)

    def list_observations(self, ref: Reference, *, limit: int = 25, cursor: str | None = None,
                          timeout: float | None = None) -> ObservationPage:
        def decode(body):
            wire_ref, items, next_cursor = _fields(body, ref=dict, items=list, next_cursor=(str, type(None)))
            if _reference(wire_ref) != ref:
                raise ValueError
            return ObservationPage("1", ref, tuple(_observation(item) for item in items), next_cursor)

        params = {"limit": str(limit)}
        if cursor is not None:
            params["cursor"] = cursor
        return self._get(_path("observations", ref), params, timeout, decode)

    def _get(self, path, params, timeout, decode):
        duration = self._timeout if timeout is None else _positive_timeout(timeout)
        deadline = monotonic() + duration
        try:
            with self._http.stream("GET", f"{self._base}/api/v1/{path}", params=params, timeout=duration,
                                   headers={"Accept": "application/json, application/problem+json"}) as response:
                status = response.status_code
                data = bytearray()
                for chunk in response.iter_bytes():
                    if monotonic() >= deadline:
                        raise TimeoutError("GovAPI request timed out.")
                    data.extend(chunk)
                    if len(data) > 1024 * 1024:
                        raise ProtocolError("GovAPI response exceeds the size limit.", status)
                if monotonic() >= deadline:
                    raise TimeoutError("GovAPI request timed out.")
        except httpx.TimeoutException:
            raise TimeoutError("GovAPI request timed out.") from None
        except httpx.RequestError:
            raise TransportError("Unable to reach GovAPI.") from None
        try:
            body = json.loads(data.decode("utf-8"))
            media = response.headers.get("content-type", "").split(";", 1)[0].strip().lower()
            if 400 <= status <= 599 and media == "application/problem+json":
                error = _problem(body, status, response.headers.get("retry-after"))
                if error.code == "unsupported_api_version":
                    raise IncompatibleVersionError(status, problem=error)
                raise error
            if status != 200 or media != "application/json":
                raise ValueError
            (version,) = _fields(body, api_version=str)
            if version != "1":
                raise IncompatibleVersionError(status, api_version=version)
            return decode(body)
        except (ValueError, KeyError, TypeError):
            raise ProtocolError("Invalid GovAPI response.", status) from None


def _path(operation, ref):
    for value, pattern, message in (
        (ref.country, r"[a-z]{2}", "country"),
        (ref.service_id, r"[a-z0-9-]{1,64}", "service ID"),
        (ref.alias, r"[a-z0-9][a-z0-9_-]{0,31}", "alias"),
    ):
        if not re.fullmatch(pattern, value):
            code = "invalid_alias" if message == "alias" else "invalid_argument"
            raise GovAPIError(400, code, f"Invalid {message}", False)
    return "/".join(quote(part, safe="") for part in (operation, ref.country, ref.service_id, ref.alias))
