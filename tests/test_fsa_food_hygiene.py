"""Synthetic tests for the FSA public hygiene rating lookup."""

import json
import os
from pathlib import Path
import sys
import tempfile
import types
import unittest
from datetime import datetime, timezone
from unittest.mock import MagicMock, Mock, patch

from adapters import fsa_food_hygiene as fsa
from adapters.provider_status import ProviderStatusError, ProviderStatuses, bind_provider


FHRSID = 987654321  # Synthetic selector; no FSA request is made by this test.
REFERENCE = f"fhrs:{FHRSID}"
READ_AT = "2026-12-02T12:00:00Z"


def establishment(**changes):
    return {
        "FHRSID": FHRSID,
        "RatingValue": "5",
        "RatingKey": "fhrs_5_en-gb",
        "RatingDate": "2026-11-20T00:00:00",
        "SchemeType": "FHRS",
        "NewRatingPending": False,
        "BusinessName": "PRIVATE fixture name",
        "AddressLine1": "PRIVATE fixture address",
        "Phone": "PRIVATE phone",
        **changes,
    }


class FsaFoodHygieneTests(unittest.TestCase):
    def test_exact_record_projection_drops_names_addresses_and_unneeded_fields(self):
        result = fsa.project_establishment(establishment(), FHRSID, READ_AT)
        self.assertEqual(result, {
            "kind": fsa.KIND,
            "state": "FSA rating record matched",
            "events": [],
            "environment": "public",
            "scheme": "FHRS",
            "rating_value": "5",
            "rating_date": "2026-11-20T00:00:00",
            "new_rating_pending": False,
            "read_at": READ_AT,
            "source": fsa.SOURCE,
            "source_url": fsa.SOURCE_URL,
            "licence_url": fsa.LICENCE_URL,
            "attribution": fsa.ATTRIBUTION.format(date="2026-12-02"),
        })
        serialized = json.dumps(result)
        for value in ("PRIVATE fixture name", "PRIVATE fixture address", "PRIVATE phone", str(FHRSID)):
            self.assertNotIn(value, serialized)

    def test_fhrs_and_fhis_have_distinct_valid_rating_vocabularies(self):
        fhis = fsa.project_establishment(establishment(
            RatingValue="Pass and Eat Safe", RatingKey="fhis_pass_and_eat_safe", SchemeType="FHIS",
            RatingDate="2026-11-20", NewRatingPending=True,
        ), FHRSID, READ_AT)
        self.assertEqual((fhis["scheme"], fhis["rating_value"]), ("FHIS", "Pass and Eat Safe"))
        self.assertTrue(fhis["new_rating_pending"])
        for record in (
            establishment(FHRSID=True),
            establishment(FHRSID=FHRSID + 1),
            establishment(SchemeType="FHIS"),
            establishment(RatingValue="Pass", RatingKey="fhrs_5_en-gb"),
            establishment(RatingValue="secret", RatingKey="fhrs_5_en-gb"),
            establishment(NewRatingPending=1),
            establishment(RatingDate="not-a-date"),
        ):
            with self.subTest(record=record), self.assertRaises(fsa.FsaRatingError):
                fsa.project_establishment(record, FHRSID, READ_AT)

    def test_reference_is_exact_and_bounded_numeric(self):
        self.assertEqual(fsa.parse_reference(REFERENCE), FHRSID)
        for reference in ("fhrs:0", "fhrs:+1", "fhrs:1/2", "fhrs:12345678901", " fhrs:1"):
            with self.subTest(reference=reference), self.assertRaises(ValueError):
                fsa.parse_reference(reference)

    def test_http_request_is_fixed_version_bounded_and_timeout_limited(self):
        connection = Mock()
        connection.sock = Mock()
        response = MagicMock()
        response.status = 200
        response.headers.get_content_type.return_value = "application/json"
        response.read.return_value = json.dumps(establishment()).encode()
        response.__enter__.return_value = response
        connection.getresponse.return_value = response
        with patch.object(fsa, "HTTPSConnection", return_value=connection) as https, \
                patch("adapters.fsa_food_hygiene.datetime", wraps=datetime) as clock:
            clock.now.return_value = datetime(2026, 12, 2, 12, tzinfo=timezone.utc)
            result = fsa.FsaFoodHygiene().status(REFERENCE)
        https.assert_called_once_with(fsa.HOST, timeout=8)
        connection.request.assert_called_once_with("GET", f"/Establishments/{FHRSID}", headers={
            "Accept": "application/json", "x-api-version": "2", "User-Agent": "GovAPI-Core/1",
        })
        connection.sock.settimeout.assert_called_once_with(8)
        response.read.assert_called_once_with(fsa.BODY_LIMIT + 1)
        self.assertEqual(result["read_at"], READ_AT)

    def test_http_response_limit_and_duplicate_json_fields_fail_closed(self):
        for raw in (b" " * (fsa.BODY_LIMIT + 1), b'{"FHRSID":1,"FHRSID":2}'):
            connection = Mock()
            response = MagicMock()
            response.status = 200
            response.headers.get_content_type.return_value = "application/json"
            response.read.return_value = raw
            response.__enter__.return_value = response
            connection.getresponse.return_value = response
            with self.subTest(size=len(raw)), patch.object(fsa, "HTTPSConnection", return_value=connection), \
                    self.assertRaises(fsa.FsaRatingError):
                fsa.FsaFoodHygiene().status(REFERENCE)

    def test_fsa_alias_needs_no_notify_key_and_cannot_create_bell_observation(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "status.json"
            path.write_text(json.dumps({"gb": {"public-rating": REFERENCE}}), encoding="utf-8")
            with patch.dict(os.environ, {}, clear=True):
                providers = ProviderStatuses(path, {"gb": {"status_adapter": "notify-status"}})
            self.assertEqual(providers.list("gb"), {
                "kind": "FSA public hygiene rating", "references": ["public-rating"],
            })
            with patch.object(fsa.FsaFoodHygiene, "status", return_value=fsa.project_establishment(
                    establishment(), FHRSID, READ_AT)):
                result = providers.status("gb", "public-rating")
            self.assertEqual(result["scheme"], "FHRS")
            self.assertEqual(result["rating_value"], "5")
            self.assertEqual(result["read_at"], READ_AT)
            with self.assertRaisesRegex(ProviderStatusError, "cannot be archived"):
                providers.status("gb", "public-rating", watch=True)

    def test_mixed_gb_configuration_keeps_notify_key_requirement_and_routes_by_prefix(self):
        notify = Mock()
        with patch("adapters.provider_status.NotifyStatus", return_value=notify) as notify_class, \
                patch("adapters.provider_status.setting", return_value="synthetic-test-key"):
            client, errors, kind = bind_provider("gb", {"rating": REFERENCE, "message": "00000000-0000-4000-8000-000000000001"})
        self.assertIn(fsa.FsaRatingError, errors)
        self.assertIn("delivery", kind)
        notify_class.assert_called_once_with("gb", "synthetic-test-key")
        with patch.object(fsa.FsaFoodHygiene, "status", return_value={"scheme": "FHIS"}) as fsa_status:
            self.assertEqual(client.status(REFERENCE), {"scheme": "FHIS"})
            fsa_status.assert_called_once_with(REFERENCE)
        notify.status.return_value = {"state": "delivered", "events": []}
        self.assertEqual(client.status("00000000-0000-4000-8000-000000000001")["state"], "delivered")

    def test_notify_status_kind_stays_delivery_in_notify_only_and_mixed_configs(self):
        notification_id = "00000000-0000-4000-8000-000000000001"
        notify = Mock()
        notify.status.return_value = {"state": "delivered", "events": []}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "status.json"
            plugins = {"gb": {"status_adapter": "notify-status"}}
            for references in (
                {"message": notification_id},
                {"message": notification_id, "rating": REFERENCE},
            ):
                path.write_text(json.dumps({"gb": references}), encoding="utf-8")
                with patch.dict(os.environ, {}, clear=True), \
                        patch("adapters.provider_status.setting", return_value="synthetic-test-key"), \
                        patch("adapters.provider_status.NotifyStatus", return_value=notify):
                    providers = ProviderStatuses(path, plugins)
                result = providers.status("gb", "message")
                self.assertEqual(result["kind"], "delivery")
                self.assertEqual(result["state"], "delivered")
                self.assertEqual(result["events"], [])
                if "rating" not in references:
                    self.assertEqual(providers.list("gb")["kind"], "delivery")
                else:
                    self.assertIn("FSA public hygiene rating", providers.list("gb")["kind"])

    def test_invalid_fsa_reference_is_rejected_when_loading_config(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "status.json"
            path.write_text('{"gb":{"bad":"fhrs:abc"}}', encoding="utf-8")
            with patch.dict(os.environ, {}, clear=True), self.assertRaisesRegex(ValueError, "Use fhrs:"):
                ProviderStatuses(path, {"gb": {"status_adapter": "notify-status"}})

    def test_mcp_provider_tool_returns_only_allowlisted_rating_fields(self):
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

        status = fsa.project_establishment(establishment(), FHRSID, READ_AT)
        server_module = types.ModuleType("mcp.server")
        server_module.MCPServer = FakeServer
        exceptions_module = types.ModuleType("mcp.server.mcpserver.exceptions")
        exceptions_module.ToolError = RuntimeError
        mcpserver_module = types.ModuleType("mcp.server.mcpserver")
        mcpserver_module.exceptions = exceptions_module
        types_module = types.ModuleType("mcp.types")
        types_module.ToolAnnotations = FakeToolAnnotations
        with patch.dict(sys.modules, {
            "mcp.server": server_module,
            "mcp.server.mcpserver": mcpserver_module,
            "mcp.server.mcpserver.exceptions": exceptions_module,
            "mcp.types": types_module,
        }):
            import importlib
            module = importlib.import_module("mcp_server")
            with patch.object(module, "get_local", return_value=status):
                result = module.create_server(8765).tools["get_provider_status"]("gb", "public-rating")
        for key in ("scheme", "rating_value", "rating_date", "new_rating_pending", "read_at", "source",
                    "source_url", "licence_url", "attribution"):
            self.assertEqual(result[key], status[key])
        self.assertNotIn("BusinessName", result)
        self.assertNotIn(str(FHRSID), json.dumps(result))


if __name__ == "__main__":
    unittest.main()
