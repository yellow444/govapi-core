from contextlib import contextmanager
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
from threading import Thread
from types import SimpleNamespace
from unittest.mock import patch

from adapters.public_cases import EXAMPLE, NswDevelopmentApplication, PublicCaseError
from sdk_api import ReadAPI
from serve import BellExport, Handler


REFERENCE = "/au/nsw-development-application/test-case"


@contextmanager
def core(archive=None):
    class Source:
        def status(self, reference):
            if reference == "PAN-2":
                raise PublicCaseError(404, "record_not_found", "Sensitive upstream message")
            return {"state": "Determined (Approved)"}

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        server.read_api = ReadAPI()
        server.provider_statuses = SimpleNamespace(providers={"au": (
            Source(), PublicCaseError, "NSW", {"test-case": "PAN-1", "other-case": "PAN-2", "public-example": EXAMPLE}
        )})
        server.bell_exports = {"au": BellExport(archive)} if archive is not None else {}
        thread = Thread(target=server.serve_forever)
        thread.start()
        connection = HTTPConnection("127.0.0.1", server.server_port, timeout=5)

        def get(path, headers=None):
            connection.request("GET", path, headers=headers or {})
            response = connection.getresponse()
            assert response.headers["Cache-Control"] == "no-store"
            expected = "application/json" if response.status == 200 else "application/problem+json"
            assert response.headers["Content-Type"].startswith(expected)
            return response.status, json.loads(response.read())

        try:
            yield get
        finally:
            connection.close()
            server.shutdown()
            thread.join()


def test_versioned_discovery_and_status():
    with core() as get:
        _, discovery = get("/api/v1/capabilities")
        assert discovery == {"api_version": "1", "services": [
            {"country": "au", "service_id": "nsw-development-application", "display_name": "NSW development application",
             "status": "available", "observations": "not_configured"}
        ]}
        assert get("/api/v1/capabilities?country=fr")[1]["services"] == []
        _, status = get("/api/v1/status" + REFERENCE)
        assert status["value"] == {"code": "determined-approved", "label": "Determined (Approved)"}
        assert status["read_at"].endswith("Z") and status["source_event_time"] is None
        status, problem = get("/api/v1/status/au/nsw-development-application/other-case")
        assert status == 404 and problem["code"] == "record_not_found"
        assert "Sensitive" not in str(problem) and "other-case" not in str(problem)
        assert get("/api/v1/capabilities", {"Host": "invalid.test"})[1]["code"] == "access_denied"
        assert get("/api/v7/capabilities")[1]["code"] == "unsupported_api_version"
        assert get("/api/v1/status" + REFERENCE.replace("test-case", "Upper-Case"))[1]["code"] == "invalid_alias"
        assert get("/api/v1/observations" + REFERENCE)[1]["code"] == "archive_not_configured"


def test_arcgis_distinguishes_empty_and_conflicting_records():
    reader = NswDevelopmentApplication()
    for rows, expected in (([], "record_not_found"), ([{}, {}], "ambiguous_match")):
        with patch("adapters.public_cases.public_json", return_value={"features": rows}):
            try:
                reader.status("PAN-42")
            except PublicCaseError as error:
                assert error.code == expected
            else:
                raise AssertionError("Expected a typed public case error")


def test_archive_snapshot(tmp_path: Path):
    archive = tmp_path / "bell.json"

    def export(states):
        items = [{"id": f"watch:test-case:{code}", "subject": f"test-case · {label}",
                  "received_at": f"2026-01-0{day}T08:30:00Z"}
                 for day, (code, label) in enumerate(states, 1)]
        archive.write_text(json.dumps({"schema": 1, "country": "au", "organization": "local-office",
                                       "environment": "prod", "items": items}), encoding="utf-8")

    original = [("in-progress", "In Progress"), ("under-assessment", "Under Assessment")]
    export(original)
    path = "/api/v1/observations" + REFERENCE
    with core(archive) as get:
        _, first = get(path + "?limit=1")
        assert first["items"][0]["value"]["code"] == "under-assessment"
        cursor = first["next_cursor"]
        assert cursor
        export([*original, ("open", "Open")])
        assert get(path + "?limit=2&cursor=" + cursor)[1]["code"] == "invalid_cursor"
        _, second = get(path + "?limit=1&cursor=" + cursor)
        assert second["items"][0]["value"]["code"] == "in-progress"
        assert second["items"][0]["first_observed_at"] == "2026-01-01T08:30:00Z"
        assert second["next_cursor"] is None
        with patch("sdk_api.monotonic", return_value=float("inf")):
            assert get(path + "?limit=1&cursor=" + cursor)[1]["code"] == "cursor_expired"
        export([])
        assert get(path)[1]["items"] == []
