"""Sync verified FIT-Connect TEST transport events into a one-organization Bell archive."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
import re
import subprocess
import sys
from threading import Lock

from adapters.fit_connect import EVENT_LABELS, FitConnectError


class FitConnectBell:
    def __init__(self, adapter, importer, organization):
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", organization):
            raise ValueError("Use a local Bell organization alias of 1 to 64 letters, digits, underscores or hyphens.")
        self.adapter = adapter
        self.importer = importer.resolve()
        if not self.importer.is_file():
            raise ValueError("Select the bell.py importer from a local GovAPI Bell checkout.")
        self.organization = organization
        self.database = adapter.state.with_name(adapter.state.stem + "-bell.sqlite").resolve()
        if (self.database == adapter.state or self.database.parent != adapter.state.parent or
                self.database.is_relative_to(self.importer.parent)):
            raise ValueError("The Bell archive must be separate and next to the local Core state database.")
        self.lock = Lock()
        adapter.bind_bell(organization)
        self.archive([])

    def archive(self, items):
        snapshot = {"schema": 1, "country": "de", "environment": "test",
                    "organization": self.organization, "items": items}
        return self.run_importer(["--input", "-"], json.dumps(snapshot))

    def read(self):
        return self.run_importer(["--read"])

    def run_importer(self, mode, payload=None):
        env = {key: value for key, value in self.adapter.env.items() if not key.startswith("GOVAPI_")}
        # Isolated Python omits even the script's directory. Add only the configured Bell checkout.
        launch = (
            "import os, runpy, sys\n"
            "sys.argv = sys.argv[1:]\n"
            "sys.path.insert(0, os.path.dirname(sys.argv[0]))\n"
            "runpy.run_path(sys.argv[0], run_name='__main__')"
        )
        try:
            result = subprocess.run(
                [sys.executable, "-I", "-c", launch, str(self.importer), "--db", str(self.database),
                 *mode, "--output", "-"], input=payload, stdin=subprocess.DEVNULL if payload is None else None,
                text=True,
                encoding="utf-8", capture_output=True, timeout=15, check=True, env=env,
            )
            feed = json.loads(result.stdout)
            if (not isinstance(feed, dict) or not isinstance(feed.get("items"), list)
                    or (feed.get("schema"), feed.get("country"), feed.get("environment"), feed.get("organization"))
                    != (1, "de", "test", self.organization)):
                raise ValueError("Unexpected archive context.")
            return feed
        except (OSError, ValueError, subprocess.SubprocessError):
            raise FitConnectError("The local Germany TEST Bell archive is unavailable.") from None

    def collect(self, submission):
        ref, receipt = submission
        try:
            events = self.adapter.call("status", receipt)
            items = []
            for event in events:
                kind = event["type"]
                if kind not in EVENT_LABELS:
                    continue
                timestamp = datetime.fromisoformat(event["timestamp"])
                if timestamp.utcoffset() is None:
                    raise ValueError("Missing event timezone.")
                received_at = timestamp.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
                event_id = hashlib.sha256(f"{ref}|{kind}|{received_at}".encode()).hexdigest()
                items.append({"id": event_id, "subject": f"Application {ref[:8]} · {EVENT_LABELS[kind]}",
                              "received_at": received_at})
            return items
        except (FitConnectError, KeyError, TypeError, ValueError):
            return None

    def refresh(self):
        with self.lock:
            with ThreadPoolExecutor(max_workers=4) as workers:
                batches = list(workers.map(self.collect, self.adapter.recent_submissions()))
            feed = self.archive([item for batch in batches if batch is not None for item in batch])
            feed["unavailable"] = batches.count(None)
            return feed
