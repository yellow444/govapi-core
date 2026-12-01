import json
import os
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import MagicMock, patch

from adapters import fda_510k as fda
from adapters.provider_status import ProviderStatusError, ProviderStatuses
from adapters.us_records import USRecords


K_NUMBER = "K123456"  # Format-only synthetic test fixture.
REFERENCE = "fda510k:" + K_NUMBER


def result_row(**overrides):
    row = {
        "k_number": K_NUMBER,
        "decision_code": "SESE",
        "decision_description": "untrusted description is not displayed",
        "decision_date": "20260102",
        "date_received": "2025-12-03",
        "applicant": "Synthetic applicant name",
        "contact": "Synthetic private contact",
        "device_name": "Synthetic device name",
        "address_1": "Synthetic address",
    }
    return row | overrides


def payload(row=None, total=1):
    result = {"meta": {"last_updated": "2026-01-03", "results": {"total": total}}}
    if row is not None:
        result["results"] = [row]
    else:
        result["results"] = []
    return result


class Fda510kTests(unittest.TestCase):
    def test_reference_and_exact_quoted_query(self):
        self.assertEqual(fda.parse_reference(REFERENCE), K_NUMBER)
        path = fda.search_path(K_NUMBER)
        self.assertEqual(path, '/device/510k.json?search=k_number%3A%22K123456%22&limit=2')
        for invalid in ("K123456", "fda510k:k123456", "fda510k:K12345", "fda510k:K123456\n"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                fda.parse_reference(invalid)

    def test_exact_row_is_projected_and_source_date_is_separate_from_read_time(self):
        record = fda.decision_from_payload(payload(result_row()), K_NUMBER)
        self.assertEqual(record, {
            "state": "SESE · Substantially Equivalent",
            "decision_code": "SESE",
            "decision_date": "2026-01-02",
            "date_received": "2025-12-03",
            "dataset_updated_at": "2026-01-03",
        })
        with patch.object(fda, "_read_json", return_value=payload(result_row())) as read:
            result = fda.Fda510k().status(REFERENCE)
        read.assert_called_once_with(K_NUMBER)
        self.assertEqual(result["dataset_updated_at"], "2026-01-03")
        self.assertRegex(result["read_at"], r"Z$")
        self.assertEqual(result["events"], [])
        self.assertIn(fda.SOURCE_URL, result["attribution"] if fda.SOURCE_URL in result["attribution"] else result["source_url"])
        self.assertIn(fda.LICENSE_URL, result["attribution"])
        public = json.dumps(result)
        for private_or_unrequested in (K_NUMBER, "Synthetic applicant", "Synthetic private contact",
                                       "Synthetic device", "Synthetic address", "untrusted description"):
            self.assertNotIn(private_or_unrequested, public)

    def test_no_match_is_not_pending_and_update_date_is_optional(self):
        with patch.object(fda, "_read_json", return_value=None):
            result = fda.Fda510k().status(REFERENCE)
        self.assertEqual(result["state"], "No matching record in the FDA dataset")
        self.assertIsNone(result["decision_date"])
        self.assertIsNone(result["dataset_updated_at"])
        self.assertNotIn("pending", json.dumps(result).lower())
        self.assertIsNone(fda._dataset_update({"meta": {"last_updated": "unknown"}}))

    def test_rejects_mismatched_nonunique_or_invalid_records(self):
        with self.assertRaises(fda.Fda510kError):
            fda.decision_from_payload(payload(result_row(k_number="K999999")), K_NUMBER)
        with self.assertRaises(fda.Fda510kError):
            fda.decision_from_payload(payload(result_row(), total=2), K_NUMBER)
        with self.assertRaises(fda.Fda510kError):
            fda.decision_from_payload({"results": [result_row(), result_row()],
                                      "meta": {"results": {"total": 2}}}, K_NUMBER)
        for values in ({"decision_code": "UNKNOWN"}, {"decision_date": "20260231"},
                       {"date_received": None}, {"decision_date": ""}):
            with self.subTest(values=values), self.assertRaises(fda.Fda510kError):
                fda.decision_from_payload(payload(result_row(**values)), K_NUMBER)

    def test_http_request_is_one_fixed_bounded_query(self):
        connection = MagicMock()
        response_context = MagicMock()
        response = response_context.__enter__.return_value
        response.status = 200
        response.headers.get_content_type.return_value = "application/json"
        response.read.return_value = json.dumps(payload(result_row())).encode()
        connection.getresponse.return_value = response_context
        with patch.object(fda, "HTTPSConnection", return_value=connection) as https:
            actual = fda._read_json(K_NUMBER)
        https.assert_called_once_with(fda.HOST, timeout=4)
        connection.request.assert_called_once_with("GET", fda.search_path(K_NUMBER),
                                                   headers={"Accept": "application/json", "User-Agent": "GovAPI-Core/0.1"})
        connection.sock.settimeout.assert_called_once_with(8)
        self.assertEqual(actual["results"][0]["k_number"], K_NUMBER)

    def test_not_found_response_and_bad_response_fail_closed(self):
        connection = MagicMock()
        response_context = MagicMock()
        response = response_context.__enter__.return_value
        response.status = 404
        response.headers.get_content_type.return_value = "application/json"
        response.read.return_value = b'{"error":{"code":"NOT_FOUND","message":"discarded"}}'
        connection.getresponse.return_value = response_context
        with patch.object(fda, "HTTPSConnection", return_value=connection):
            self.assertIsNone(fda._read_json(K_NUMBER))
        response.read.return_value = b'{"error":{"code":"OTHER","message":"private"}}'
        with patch.object(fda, "HTTPSConnection", return_value=connection), self.assertRaises(fda.Fda510kError):
            fda._read_json(K_NUMBER)

    def test_provider_composite_needs_no_credentials_and_fda_is_not_bell(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "status.json"
            chicago_number = "SR00-00000000"
            path.write_text(json.dumps({"us": {
                "my-device": REFERENCE,
                "street-repair": "chicago:saved:" + chicago_number,
            }}), encoding="utf-8")
            (Path(temp) / f"{chicago_number}.json").write_text(json.dumps([{
                "sr_number": chicago_number, "status": "Open", "created_date": "2021-08-03T11:01:02",
            }]), encoding="utf-8")
            with patch.dict(os.environ, {}, clear=True):
                providers = ProviderStatuses(path, {"us": {"status_adapter": "uscis-sandbox"}})
            self.assertEqual(providers.list("us")["kind"], "US public records")
            with patch.object(fda, "_read_json", return_value=payload(result_row())):
                result = providers.status("us", "my-device")
            self.assertEqual(result["kind"], fda.KIND)
            self.assertEqual(result["decision_code"], "SESE")
            chicago = providers.status("us", "street-repair")
            self.assertEqual(chicago["state"], "Open")
            with self.assertRaises(ProviderStatusError):
                providers.status("us", "my-device", watch=True)
            with self.assertRaises(ValueError):
                USRecords(None, temp, {K_NUMBER.lower(): REFERENCE}, fda.Fda510k())

    def test_mcp_provider_tool_returns_only_projected_public_fields(self):
        class FakeServer:
            def __init__(self, *_args, **_kwargs):
                self.tools = {}

            def resource(self, *_args, **_kwargs):
                return lambda function: function

            def tool(self, *_args, **_kwargs):
                def register(function):
                    self.tools[function.__name__] = function
                    return function
                return register

        class FakeToolAnnotations:
            def __init__(self, **_kwargs):
                pass

        server_module = types.ModuleType("mcp.server")
        server_module.MCPServer = FakeServer
        exceptions_module = types.ModuleType("mcp.server.mcpserver.exceptions")
        exceptions_module.ToolError = RuntimeError
        mcpserver_module = types.ModuleType("mcp.server.mcpserver")
        mcpserver_module.exceptions = exceptions_module
        types_module = types.ModuleType("mcp.types")
        types_module.ToolAnnotations = FakeToolAnnotations
        status = {
            "kind": fda.KIND, "state": "SESE · Substantially Equivalent", "decision_code": "SESE",
            "decision_date": "2026-01-02", "date_received": "2025-12-03", "dataset_updated_at": "2026-01-03",
            "dataset_freshness": "FDA dataset updated 2026-01-03", "read_at": "2026-01-04T12:00:00Z",
            "events": [], "source": fda.SOURCE, "source_url": fda.SOURCE_URL, "api_url": fda.API_URL,
            "licence_url": fda.LICENSE_URL, "attribution": "Synthetic attribution.", "environment": "public",
        }
        with patch.dict("sys.modules", {
            "mcp.server": server_module,
            "mcp.server.mcpserver": mcpserver_module,
            "mcp.server.mcpserver.exceptions": exceptions_module,
            "mcp.types": types_module,
        }):
            import importlib
            module = importlib.import_module("mcp_server")
            with patch.object(module, "get_local", return_value=status):
                result = module.create_server(8765).tools["get_provider_status"]("us", "my-device")
        self.assertEqual(result["country"], "us")
        self.assertEqual(result["status"], status["state"])
        self.assertEqual(result["events"], [])
        for key in ("decision_code", "decision_date", "date_received", "dataset_updated_at", "dataset_freshness",
                    "read_at", "source", "source_url", "api_url", "licence_url", "attribution", "environment"):
            self.assertEqual(result[key], status[key])
        self.assertNotIn(K_NUMBER, json.dumps(result))


if __name__ == "__main__":
    unittest.main()
