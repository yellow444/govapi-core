import json
import os
from pathlib import Path
import importlib
import sys
import tempfile
import types
import unittest
from unittest.mock import MagicMock, Mock, patch

from adapters.prh_company_status import (
    ATTRIBUTION,
    KIND,
    LICENCE_URL,
    PrhAmbiguous,
    PrhCompanyStatus,
    PrhNotFound,
    PrhUnavailable,
    SOURCE,
    SOURCE_URL,
    parse_reference,
    published_company,
)
from adapters.provider_status import ProviderStatusError, ProviderStatuses


BUSINESS_ID = "1234567-1"  # PRH's documented structural example; synthetic fixture only.
READ_AT = "2026-12-01T12:00:00Z"


def company_record(business_id=BUSINESS_ID):
    return {
        "businessId": {"value": business_id, "source": "fixture"},
        "names": [{"name": "Private fixture company name"}],
        "addresses": [{"street": "Private fixture address"}],
        "website": {"url": "https://private.example"},
        "tradeRegisterStatus": "1_1",
        "status": "1",
        "companySituations": [{
            "type": "SANE", "registrationDate": "2025-03-04", "endDate": None,
        }],
        "registeredEntries": [{"type": "1_1", "authority": "fixture"}],
        "registrationDate": "2020-05-06",
        "endDate": None,
        "lastModified": "2026-11-30T09:08:07",
    }


def response_body(*rows, total=None):
    if total is None:
        total = len(rows)
    return json.dumps({"totalResults": total, "companies": list(rows)}).encode()


class PrhCompanyStatusTests(unittest.TestCase):
    def test_exact_record_projection_excludes_names_addresses_and_raw_fields(self):
        result = published_company(response_body(company_record()), BUSINESS_ID, READ_AT)
        self.assertEqual(result, {
            "kind": KIND,
            "state": "Company record matched; source status codes follow",
            "events": [],
            "environment": "prod",
            "trade_register_status_code": "1_1",
            "business_id_status_code": "1",
            "company_situations": [{"code": "SANE", "registered_on": "2025-03-04", "ended_on": None}],
            "registration_date": "2020-05-06",
            "end_date": None,
            "record_last_modified": "2026-11-30T09:08:07",
            "read_at": READ_AT,
            "source": SOURCE,
            "source_url": SOURCE_URL,
            "licence_url": LICENCE_URL,
            "attribution": ATTRIBUTION,
        })
        serialized = json.dumps(result)
        for private in ("Private fixture company name", "Private fixture address", "private.example", "registeredEntries"):
            self.assertNotIn(private, serialized)
        self.assertNotIn(BUSINESS_ID, serialized)

    def test_missing_ambiguous_and_invalid_responses_are_distinct(self):
        with self.assertRaises(PrhNotFound):
            published_company(response_body(total=0), BUSINESS_ID, READ_AT)
        with self.assertRaises(PrhAmbiguous):
            published_company(response_body(company_record(), total=2), BUSINESS_ID, READ_AT)
        with self.assertRaises(PrhAmbiguous):
            published_company(response_body(company_record(), company_record()), BUSINESS_ID, READ_AT)
        with self.assertRaises(PrhUnavailable):
            published_company(response_body(company_record("7654321-0")), BUSINESS_ID, READ_AT)
        with self.assertRaises(PrhUnavailable):
            published_company(b'{"totalResults":1,"totalResults":1,"companies":[]}', BUSINESS_ID, READ_AT)

    def test_invalid_source_fields_fail_closed(self):
        cases = (
            {"tradeRegisterStatus": None},
            {"lastModified": "2026-11-30T09:08:07Z"},
            {"registrationDate": "2026-02-30"},
            {"companySituations": [{"type": "UNEXPECTED"}]},
        )
        for changes in cases:
            row = company_record()
            row.update(changes)
            with self.subTest(changes=changes), self.assertRaises(PrhUnavailable):
                published_company(response_body(row), BUSINESS_ID, READ_AT)

    def test_accepts_more_than_sixteen_schema_valid_company_situations(self):
        row = company_record()
        row["companySituations"] = [
            {"type": "SANE", "registrationDate": "2025-03-04", "endDate": None, "source": "fixture"}
            for _ in range(17)
        ]
        result = published_company(response_body(row), BUSINESS_ID, READ_AT)
        self.assertEqual(len(result["company_situations"]), 17)

    def test_reference_format_and_single_bounded_https_lookup(self):
        self.assertEqual(parse_reference("prh:" + BUSINESS_ID), BUSINESS_ID)
        for reference in ("prh:123456-1", "prh:12345678-1", "prh:1234567-12", "prh:1234567-1/extra"):
            with self.subTest(reference=reference), self.assertRaises(ValueError):
                parse_reference(reference)

        connection = Mock()
        response = MagicMock()
        response.status = 200
        response.headers.get_content_type.return_value = "application/json"
        response.read.return_value = response_body(company_record())
        response.__enter__.return_value = response
        connection.getresponse.return_value = response
        with patch("adapters.prh_company_status.HTTPSConnection", return_value=connection) as connect, \
                patch("adapters.prh_company_status.datetime") as clock:
            clock.now.return_value.isoformat.return_value = READ_AT.replace("Z", "+00:00")
            result = PrhCompanyStatus().status("prh:" + BUSINESS_ID)
        connect.assert_called_once_with("avoindata.prh.fi", timeout=8)
        connection.request.assert_called_once_with(
            "GET", "/opendata-ytj-api/v3/companies?businessId=1234567-1",
            headers={"Accept": "application/json", "User-Agent": "GovAPI-Core/1"},
        )
        response.read.assert_called_once_with(256 * 1024 + 1)
        self.assertEqual(result["read_at"], READ_AT)

    def test_provider_route_needs_no_qa_credentials_and_does_not_enable_bell(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "status.json"
            path.write_text(json.dumps({"fi": {"company": "prh:" + BUSINESS_ID}}), encoding="utf-8")
            with patch.dict(os.environ, {}, clear=True):
                providers = ProviderStatuses(path, {"fi": {"status_adapter": "suomi-qa-events"}})
            self.assertEqual(providers.list("fi"), {"kind": KIND, "references": ["company"]})
            connection = Mock()
            response = MagicMock()
            response.status = 200
            response.headers.get_content_type.return_value = "application/json"
            response.read.return_value = response_body(company_record())
            response.__enter__.return_value = response
            connection.getresponse.return_value = response
            with patch("adapters.prh_company_status.HTTPSConnection", return_value=connection), \
                    patch("adapters.prh_company_status.datetime") as clock:
                clock.now.return_value.isoformat.return_value = READ_AT.replace("Z", "+00:00")
                result = providers.status("fi", "company")
            self.assertEqual(result["kind"], KIND)
            self.assertEqual(result["trade_register_status_code"], "1_1")
            self.assertEqual(result["record_last_modified"], "2026-11-30T09:08:07")
            self.assertNotIn("Private fixture company name", json.dumps(result))
            with self.assertRaises(ProviderStatusError):
                providers.status("fi", "company", watch=True)
            self.assertEqual(connection.request.call_count, 1)

    def test_invalid_prh_reference_is_not_reported_as_missing_credentials(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "status.json"
            path.write_text(json.dumps({"fi": {"company": "prh:123-1"}}), encoding="utf-8")
            with patch.dict(os.environ, {}, clear=True), self.assertRaisesRegex(ValueError, "Use prh:"):
                ProviderStatuses(path, {"fi": {"status_adapter": "suomi-qa-events"}})

    def test_mcp_status_preserves_allowlisted_fields_and_attribution(self):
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

        status = {
            "kind": KIND,
            "state": "Company record matched; source status codes follow",
            "events": [],
            "trade_register_status_code": "1_1",
            "business_id_status_code": "1",
            "company_situations": [],
            "registration_date": "2020-05-06",
            "end_date": None,
            "record_last_modified": "2026-11-30T09:08:07",
            "read_at": READ_AT,
            "source": SOURCE,
            "source_url": SOURCE_URL,
            "licence_url": LICENCE_URL,
            "attribution": ATTRIBUTION,
            "environment": "prod",
        }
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
            module = importlib.import_module("mcp_server")
            with patch.object(module, "get_local", return_value=status):
                server = module.create_server(8765)
                result = server.tools["get_provider_status"]("fi", "company")
        for key in (
            "trade_register_status_code", "business_id_status_code", "company_situations",
            "registration_date", "end_date", "record_last_modified", "read_at", "source",
            "source_url", "licence_url", "attribution",
        ):
            self.assertEqual(result[key], status[key])
        self.assertNotIn(BUSINESS_ID, json.dumps(result))
        self.assertNotIn("company_name", result)
        self.assertNotIn("address", result)


if __name__ == "__main__":
    unittest.main()
