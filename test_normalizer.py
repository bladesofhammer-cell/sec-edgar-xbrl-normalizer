import json
import unittest
from pathlib import Path

from normalizer import normalize_companyfacts

FIXTURE = Path(__file__).parent / "fixtures" / "aapl_sample_facts.json"


class TestNormalizer(unittest.TestCase):
    def setUp(self) -> None:
        self.raw = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_latest_10k_facts(self) -> None:
        out = normalize_companyfacts(self.raw, form="10-K", latest_only=True)
        self.assertEqual(out["cik"], "0000320193")
        self.assertEqual(out["entity_name"], "Apple Inc.")
        self.assertEqual(out["metrics"]["revenue"]["val"], 383285000000)
        self.assertEqual(out["metrics"]["revenue"]["unit"], "USD")
        self.assertEqual(out["metrics"]["net_income"]["val"], 96995000000)
        self.assertEqual(out["metrics"]["total_assets"]["val"], 352583000000)
        self.assertEqual(out["metrics"]["diluted_eps"]["val"], 6.13)
        self.assertEqual(out["metrics"]["diluted_eps"]["unit"], "USD/shares")
        self.assertIn("gross_profit", out["missing_metrics"])

    def test_form_filter_10q(self) -> None:
        out = normalize_companyfacts(self.raw, metrics=["revenue"], form="10-Q", latest_only=True)
        self.assertEqual(out["metrics"]["revenue"]["val"], 119575000000)
        self.assertEqual(out["metrics"]["revenue"]["fp"], "Q1")

    def test_history_mode(self) -> None:
        out = normalize_companyfacts(self.raw, metrics=["revenue"], form="10-K", latest_only=False)
        rev = out["metrics"]["revenue"]
        self.assertIsInstance(rev, list)
        self.assertEqual(len(rev), 2)
        self.assertEqual(rev[0]["fy"], 2023)
        self.assertEqual(rev[1]["fy"], 2022)

    def test_fallback_tag_and_missing(self) -> None:
        minimal = {
            "cik": 123,
            "entityName": "Test Corp",
            "facts": {
                "us-gaap": {
                    "Revenues": {
                        "units": {
                            "USD": [{"end": "2024-12-31", "val": 500, "fy": 2024, "fp": "FY", "form": "10-K", "filed": "2025-02-01", "accn": "0001"}]
                        }
                    }
                }
            },
        }
        out = normalize_companyfacts(minimal, metrics=["revenue", "net_income"], form="10-K")
        self.assertEqual(out["cik"], "0000000123")
        self.assertEqual(out["metrics"]["revenue"]["source_tag"], "Revenues")
        self.assertEqual(out["missing_metrics"], ["net_income"])


if __name__ == "__main__":
    unittest.main()
