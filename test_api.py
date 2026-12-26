import json
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

import api
from api import app

FIXTURE = Path(__file__).parent / "fixtures" / "aapl_sample_facts.json"


class TestAPI(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)
        # Clear cache and reset stats
        api._cache.clear()
        api._cache_hits = 0
        api._cache_misses = 0
        self.raw = json.loads(FIXTURE.read_text(encoding="utf-8"))

    @patch("api.fetch_companyfacts", new_callable=AsyncMock)
    def test_get_companyfacts(self, mock_fetch: AsyncMock) -> None:
        mock_fetch.return_value = self.raw

        # First request: cache miss
        response = self.client.get("/v1/companyfacts/320193")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["cik"], "0000320193")
        self.assertEqual(data["entity_name"], "Apple Inc.")
        self.assertEqual(data["metrics"]["revenue"]["val"], 383285000000)
        self.assertEqual(data["metrics"]["net_income"]["val"], 96995000000)
        self.assertEqual(data["metrics"]["total_assets"]["val"], 352583000000)
        self.assertEqual(data["metrics"]["diluted_eps"]["val"], 6.13)
        self.assertIn("gross_profit", data["missing_metrics"])

        # Check cache stats
        stats = self.client.get("/v1/metrics").json()
        self.assertEqual(stats["misses"], 1)
        self.assertEqual(stats["hits"], 0)
        self.assertEqual(stats["size"], 1)

        # Second request: cache hit
        response2 = self.client.get("/v1/companyfacts/320193")
        self.assertEqual(response2.status_code, 200)
        stats2 = self.client.get("/v1/metrics").json()
        self.assertEqual(stats2["hits"], 1)
        self.assertEqual(stats2["misses"], 1)
        self.assertEqual(stats2["size"], 1)

        # Ensure fetch was called only once
        mock_fetch.assert_awaited_once()

    def test_post_normalize(self) -> None:
        response = self.client.post("/v1/normalize", json=self.raw)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["cik"], "0000320193")
        self.assertEqual(data["entity_name"], "Apple Inc.")
        self.assertEqual(data["metrics"]["revenue"]["val"], 383285000000)
        self.assertEqual(data["metrics"]["net_income"]["val"], 96995000000)
        self.assertEqual(data["metrics"]["total_assets"]["val"], 352583000000)
        self.assertEqual(data["metrics"]["diluted_eps"]["val"], 6.13)
        self.assertIn("gross_profit", data["missing_metrics"])

    def test_post_normalize_with_query_params(self) -> None:
        response = self.client.post(
            "/v1/normalize?metrics=revenue&form=10-Q&latest_only=true",
            json=self.raw,
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["metrics"]["revenue"]["val"], 119575000000)
        self.assertEqual(data["metrics"]["revenue"]["fp"], "Q1")
        # Ensure only revenue is returned
        self.assertNotIn("net_income", data["metrics"])

    def test_metrics_endpoint(self) -> None:
        # Initially empty
        stats = self.client.get("/v1/metrics").json()
        self.assertEqual(stats["size"], 0)
        self.assertEqual(stats["hits"], 0)
        self.assertEqual(stats["misses"], 0)
        self.assertEqual(stats["ttl"], 3600)

    def test_get_companyfacts_not_found(self) -> None:
        with patch("api.fetch_companyfacts", new_callable=AsyncMock) as mock_fetch:
            from fastapi import HTTPException
            mock_fetch.side_effect = HTTPException(status_code=404, detail="CIK 0000000000 not found in SEC EDGAR")
            response = self.client.get("/v1/companyfacts/0000000000")
            self.assertEqual(response.status_code, 404)
            self.assertIn("not found", response.json()["detail"])


if __name__ == "__main__":
    unittest.main()
