import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

import api
from api import app

FIXTURE = Path(__file__).parent / "fixtures" / "aapl_sample_facts.json"


class _FakeResponse:
    status_code = 200

    def json(self):
        return {"valid": True}


class _FakeAsyncClient:
    def __init__(self, *args, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    async def post(self, *args, **kwargs):
        return _FakeResponse()


class TestX402Payment(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)
        api._cache.clear()
        api._cache_hits = 0
        api._cache_misses = 0
        app.openapi_schema = None
        self.raw = json.loads(FIXTURE.read_text(encoding="utf-8"))
        self.env = patch.dict(
            os.environ,
            {
                "X402_ENABLED": "true",
                "X402_TEST_TOKEN": "valid-token",
                "X402_PROVIDER_URL": "",
                "X402_PAY_TO": "0xTestPayTo",
                "X402_PRICE": "1000",
            },
            clear=False,
        )
        self.env.start()

    def tearDown(self) -> None:
        self.env.stop()

    def test_missing_token_returns_402(self) -> None:
        response = self.client.post("/v1/normalize", json=self.raw)
        self.assertEqual(response.status_code, 402)
        body = response.json()
        self.assertEqual(body["error"], "payment_required")
        self.assertIn("accepts", body)
        self.assertEqual(body["accepts"][0]["scheme"], "exact")

    def test_invalid_token_returns_402(self) -> None:
        response = self.client.post(
            "/v1/normalize",
            json=self.raw,
            headers={"X-PAYMENT": "invalid-token"},
        )
        self.assertEqual(response.status_code, 402)

    def test_valid_header_token_allows_request(self) -> None:
        response = self.client.post(
            "/v1/normalize",
            json=self.raw,
            headers={"X-PAYMENT": "valid-token"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["cik"], "0000320193")

    def test_valid_query_token_allows_request(self) -> None:
        response = self.client.post(
            "/v1/normalize?x402_token=valid-token",
            json=self.raw,
        )
        self.assertEqual(response.status_code, 200)

    def test_health_and_docs_are_public(self) -> None:
        self.assertEqual(self.client.get("/health").status_code, 200)
        self.assertEqual(self.client.get("/v1/health").status_code, 200)
        self.assertEqual(self.client.get("/docs").status_code, 200)
        self.assertEqual(self.client.get("/openapi.json").status_code, 200)

    def test_disabled_allows_request_without_token(self) -> None:
        with patch.dict(os.environ, {"X402_ENABLED": "false"}, clear=False):
            response = self.client.post("/v1/normalize", json=self.raw)
            self.assertEqual(response.status_code, 200)

    def test_provider_validation_allows_request(self) -> None:
        with patch.dict(
            os.environ,
            {
                "X402_PROVIDER_URL": "http://provider.test",
                "X402_TEST_TOKEN": "",
            },
            clear=False,
        ), patch("x402_payment.httpx.AsyncClient", _FakeAsyncClient):
            response = self.client.post(
                "/v1/normalize",
                json=self.raw,
                headers={"X-PAYMENT": "provider-token"},
            )
            self.assertEqual(response.status_code, 200)

    def test_openapi_documents_402(self) -> None:
        schema = self.client.get("/openapi.json").json()
        operation = schema["paths"]["/v1/normalize"]["post"]
        self.assertIn("402", operation["responses"])
        self.assertIn("X402Payment", schema["components"]["securitySchemes"])
