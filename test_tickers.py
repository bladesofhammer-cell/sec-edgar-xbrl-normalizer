import json
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

import api
from api import app
from tickers import build_ticker_map

FIXTURE = Path(__file__).parent / "fixtures" / "aapl_sample_facts.json"


class TestTickerLookup(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)
        api._cache.clear()
        api._cache_hits = 0
        api._cache_misses = 0
        api._total_requests = 0
        api._ticker_counts.clear()
        api._endpoint_counts.clear()
        self.raw = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_build_ticker_map(self) -> None:
        sample = {
            "0": {"cik_str": 320193, "ticker": "AAPL", "title": "Apple Inc."},
            "1": {"cik_str": 789019, "ticker": "msft", "title": "Microsoft Corp."},
        }
        m = build_ticker_map(sample)
        self.assertEqual(m["AAPL"], "0000320193")
        self.assertEqual(m["MSFT"], "0000789019")

    @patch("api.fetch_companyfacts", new_callable=AsyncMock)
    @patch("api.resolve_ticker_to_cik", new_callable=AsyncMock)
    def test_get_by_ticker_and_usage_metrics(self, mock_resolve: AsyncMock, mock_fetch: AsyncMock) -> None:
        mock_resolve.return_value = "0000320193"
        mock_fetch.return_value = self.raw

        resp = self.client.get("/v1/ticker/aapl?metrics=revenue,diluted_eps")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["entity_name"], "Apple Inc.")
        self.assertEqual(data["metrics"]["revenue"]["val"], 383285000000)
        self.assertEqual(data["metrics"]["diluted_eps"]["val"], 6.13)

        stats = self.client.get("/v1/metrics").json()
        self.assertEqual(stats["total_requests"], 1)
        self.assertEqual(stats["top_tickers"]["AAPL"], 1)
        self.assertEqual(stats["endpoint_counts"]["/v1/ticker/{symbol}"], 1)


if __name__ == "__main__":
    unittest.main()
