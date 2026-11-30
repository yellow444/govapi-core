"""Read a local Bell archive of published Madrid protection actions."""

from datetime import date, datetime, timedelta
from pathlib import Path
import hmac
import json
import re

from govapi_mcp.contracts import LOCAL_REFERENCE
from .madrid_designations import LABELS, SOURCE_URL


SOURCE = "madrid"
HEX = re.compile(r"[a-f0-9]{64}")
ORG = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
UTC = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|\+00:00)")
FIELDS = {"key", "code", "recorded_on", "published_on", "extract_date", "observed_at"}
LIMIT = 4 * 1024 * 1024


def calendar_day(value):
    if not isinstance(value, str):
        return False
    try:
        return date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def unique_pairs(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate keys in the Madrid archive.")
    return result


class MadridArchive:
    def __init__(self, path, madrid):
        self.path = path.resolve()
        if self.path.is_relative_to(Path(__file__).resolve().parents[1]):
            raise ValueError("Keep the Madrid archive outside the Core checkout.")
        self.madrid = madrid
        self.scope = None
        self.read(1)

    def read(self, limit):
        with self.path.open("rb") as stream:
            raw = stream.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise ValueError("The Madrid archive exceeds the file size limit.")
        feed = json.loads(raw, object_pairs_hook=unique_pairs)
        if (not isinstance(feed, dict) or set(feed) != {"schema", "service", "country", "environment",
                "organization", "case_binding", "items"} or type(feed["schema"]) is not int or feed["schema"] != 1
                or feed["service"] != SOURCE or feed["environment"] != "prod"
                or not isinstance(feed["organization"], str) or not ORG.fullmatch(feed["organization"])
                or not isinstance(feed["case_binding"], list) or len(feed["case_binding"]) != 2):
            raise ValueError("Invalid Madrid archive context.")
        country, organization = feed["country"], feed["organization"]
        alias, binding = feed["case_binding"]
        if (not isinstance(country, str) or not re.fullmatch(r"[a-z]{2}", country)
                or not isinstance(alias, str) or not LOCAL_REFERENCE.fullmatch(alias)
                or not isinstance(binding, str) or not HEX.fullmatch(binding)
                or alias not in self.madrid.aliases(country)
                or not hmac.compare_digest(self.madrid.archive_binding(country, alias), binding)):
            raise ValueError("The Madrid archive does not match the configured registration and office.")
        scope = country, alias, organization
        if self.scope is not None and self.scope != scope:
            raise ValueError("The Madrid archive context changed.")
        if not isinstance(feed["items"], list) or not feed["items"]:
            raise ValueError("Expected at least one Madrid observation.")
        seen = set()
        events = []
        for item in feed["items"]:
            if (not isinstance(item, dict) or set(item) not in (FIELDS, FIELDS | {"notified_on"})
                    or not all(isinstance(value, str) for value in item.values())
                    or not HEX.fullmatch(item["key"]) or item["key"] in seen or item["code"] not in LABELS
                    or not UTC.fullmatch(item["observed_at"])
                    or not all(calendar_day(item[key]) for key in ("recorded_on", "published_on", "extract_date"))
                    or max(item["recorded_on"], item["published_on"]) > item["extract_date"]
                    or "notified_on" in item and not calendar_day(item["notified_on"])):
                raise ValueError("Invalid or repeated Madrid observation.")
            when = datetime.fromisoformat(item["observed_at"])
            if when.utcoffset() != timedelta(0):
                raise ValueError("Expected a UTC timestamp for the Madrid observation.")
            seen.add(item["key"])
            details = {key: item[key] for key in ("recorded_on", "published_on", "notified_on", "extract_date", "observed_at")
                       if key in item}
            row = {"alias": alias, "code": item["code"], "status": LABELS[item["code"]], **details}
            events.append((when, item["published_on"], item["key"], row))
        self.scope = scope
        events.sort(reverse=True)
        return {"country": country, "environment": "prod", "source": SOURCE, "source_url": SOURCE_URL,
                "notifications": [row for _, _, _, row in events[:limit]]}
