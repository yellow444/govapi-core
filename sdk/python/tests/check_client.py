import unittest

import httpx

from govapi_client import Client, GovAPIError, IncompatibleVersionError, ProtocolError, Reference, TimeoutError


class ClientTests(unittest.TestCase):
    def test_future_status_code_survives(self):
        ref = Reference("au", "nsw-development-application", "public-example")
        payload = {
            "api_version": "1", "ref": vars(ref), "read_at": "2026-01-01T10:00:00Z",
            "source": {"id": "test", "name": "Test", "evidence_mode": "local_fixture"},
            "value": {"code": "future-code", "label": None},
            "source_event_time": {"precision": "date", "value": "2026-01-01"},
            "extra": True,
        }
        with Client(transport=httpx.MockTransport(lambda _: httpx.Response(200, json=payload))) as client:
            result = client.get_status(ref)
        self.assertEqual(result.value.code, "future-code")
        self.assertIsNone(result.value.label)
        self.assertEqual(result.source_event_time.value, "2026-01-01")

    def test_problem_and_incompatible_version(self):
        for status, code, error_type in (
            (429, "rate_limited", GovAPIError),
            (404, "unsupported_api_version", IncompatibleVersionError),
        ):
            with self.subTest(code=code):
                response = httpx.Response(status, headers={"Content-Type": "application/problem+json", "Retry-After": "30"},
                                          json={"type": f"urn:govapi:problem:{code}", "title": "Title",
                                                "status": status, "code": code, "retryable": status == 429})
                with Client(transport=httpx.MockTransport(lambda _: response)) as client:
                    with self.assertRaises(error_type) as error:
                        client.list_capabilities()
                problem = error.exception if status == 429 else error.exception.problem
                self.assertEqual(problem.code, code)
                self.assertEqual(problem.retry_after, 30)

    def test_missing_field(self):
        def handler(_):
            return httpx.Response(200, json={"api_version": "1", "services": None})

        with Client(transport=httpx.MockTransport(handler)) as client:
            with self.assertRaises(ProtocolError):
                client.list_capabilities()

    def test_timeout(self):
        def handler(_):
            raise httpx.ReadTimeout("upstream")

        with Client(transport=httpx.MockTransport(handler)) as client:
            with self.assertRaises(TimeoutError):
                client.list_capabilities(timeout=0.1)
