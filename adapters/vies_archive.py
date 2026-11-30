"""Validate the local Bell export for a single manual VIES check series."""

from datetime import date, datetime, timedelta
import hmac
import json
from pathlib import Path
import re

from .eu_vies import EXAMPLES, ISSUERS, SOURCE, _unique_pairs
from govapi_mcp.contracts import LOCAL_REFERENCE


class ViesArchive:
    def __init__(self, path, vies):
        self.path = path.resolve()
        if self.path.is_relative_to(Path(__file__).resolve().parents[1]):
            raise ValueError("Keep the VIES archive outside the Core checkout.")
        self.vies = vies
        self.scope = None
        self.read(1)

    def read(self, limit):
        with self.path.open("rb") as stream:
            raw = stream.read(4 * 1024 * 1024 + 1)
        if len(raw) > 4 * 1024 * 1024:
            raise ValueError("The VIES archive exceeds the file size limit.")
        feed = json.loads(raw, object_pairs_hook=_unique_pairs)
        if (not isinstance(feed, dict) or set(feed) != {"schema", "service", "country", "environment",
                "organization", "case_binding", "items"} or type(feed["schema"]) is not int or feed["schema"] != 1
                or feed["service"] != "vies" or not isinstance(feed["organization"], str)
                or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", feed["organization"])
                or not isinstance(feed["case_binding"], list) or len(feed["case_binding"]) != 2):
            raise ValueError("Invalid VIES archive context.")
        country, env = feed["country"], feed["environment"]
        alias, binding = feed["case_binding"]
        if (not isinstance(country, str) or country not in self.vies.production
                or not isinstance(alias, str) or not LOCAL_REFERENCE.fullmatch(alias)
                or env != ("test" if alias in EXAMPLES else "prod") or not isinstance(binding, str)
                or not re.fullmatch(r"[0-9a-f]{64}", binding)
                or not hmac.compare_digest(self.vies.binding(country, alias), binding)):
            raise ValueError("The VIES archive does not match the configured counterparty.")
        scope = country, alias, feed["organization"]
        if self.scope is not None and self.scope != scope:
            raise ValueError("The VIES archive context changed.")
        if not isinstance(feed["items"], list) or not feed["items"]:
            raise ValueError("Expected at least one VIES observation.")
        seen = set()
        events = []
        for item in feed["items"]:
            if (not isinstance(item, dict) or set(item) != {"id", "subject", "received_at"}
                    or not all(isinstance(v, str) for v in item.values())):
                raise ValueError("Invalid VIES archive observation.")
            match = re.fullmatch(r"vies:(\d{4}-\d{2}-\d{2}):(valid|invalid)", item["id"], flags=re.ASCII)
            if not match or item["id"] in seen:
                raise ValueError("Invalid or repeated VIES observation.")
            day, state = match.groups()
            if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|\+00:00)", item["received_at"]):
                raise ValueError("Expected the UTC time of the local VIES observation.")
            when = datetime.fromisoformat(item["received_at"])
            if (date.fromisoformat(day).isoformat() != day or when.utcoffset() != timedelta(0)
                    or item["subject"] != "VAT registration " + state
                    or alias in EXAMPLES and (state == "valid") != (alias == "test-valid")):
                raise ValueError("Invalid VIES observation state or time.")
            seen.add(item["id"])
            events.append((when, {"alias": alias, "valid": state == "valid", "checked_on": day,
                                  "observed_at": item["received_at"]}))
        self.scope = scope
        events.sort(key=lambda event: event[0], reverse=True)
        return {"country": country, "issuer": ISSUERS[country], "environment": env, "source": "vies",
                "source_url": SOURCE, "notifications": [e for _, e in events[:limit]]}
