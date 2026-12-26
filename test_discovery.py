import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from api import app


class TestAgentDiscovery(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)

    def test_llms_txt(self) -> None:
        resp = self.client.get("/llms.txt")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("/v1/ticker/", resp.text)
        self.assertIn("/.well-known/agent.json", resp.text)
        self.assertIn("/.well-known/agent-card.json", resp.text)

    def test_robots_txt(self) -> None:
        resp = self.client.get("/robots.txt")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("Allow: /", resp.text)
        self.assertIn("llms.txt", resp.text)
        self.assertIn("/.well-known/agent-card.json", resp.text)

    def test_agent_card_public_even_with_x402_enabled(self) -> None:
        with patch.dict(os.environ, {"X402_ENABLED": "true"}, clear=False):
            for path in ("/llms.txt", "/robots.txt", "/.well-known/agent.json", "/.well-known/agent-card.json"):
                resp = self.client.get(path)
                self.assertEqual(resp.status_code, 200, f"{path} should stay public under x402")
            card = self.client.get("/.well-known/agent.json").json()
            self.assertEqual(card["name"], "SEC EDGAR XBRL Normalizer")
            self.assertTrue(len(card["skills"]) >= 2)
            self.assertTrue(card["payments"]["x402Enabled"])

    def test_agent_card_v1_public_even_with_x402_enabled(self) -> None:
        with patch.dict(os.environ, {"X402_ENABLED": "true"}, clear=False):
            resp = self.client.get("/.well-known/agent-card.json")
            self.assertEqual(resp.status_code, 200)
            card = resp.json()
            self.assertEqual(card["name"], "SEC EDGAR XBRL Normalizer")
            self.assertEqual(card["version"], "1.0.0")
            self.assertEqual(len(card["supportedInterfaces"]), 1)
            self.assertEqual(card["supportedInterfaces"][0]["protocolVersion"], "1.0")
            self.assertEqual(card["supportedInterfaces"][0]["protocolBinding"], "HTTP+JSON")
            self.assertIn("x402", card["securitySchemes"])
            self.assertEqual(card["securitySchemes"]["x402"]["name"], "X-PAYMENT")
            self.assertTrue(len(card["skills"]) >= 2)

    def test_agent_card_v1_security_schemes_empty_when_x402_disabled(self) -> None:
        with patch.dict(os.environ, {"X402_ENABLED": "false"}, clear=False):
            resp = self.client.get("/.well-known/agent-card.json")
            self.assertEqual(resp.status_code, 200)
            card = resp.json()
            self.assertEqual(card["securitySchemes"], {})


if __name__ == "__main__":
    unittest.main()
