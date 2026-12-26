import unittest
from fastapi.testclient import TestClient
from api import app


class TestA2AProtocol(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_get_task_returns_32001(self):
        r = self.client.get("/tasks/does-not-exist")
        self.assertEqual(r.status_code, 404)
        self.assertEqual(r.json()["error"]["code"], -32001)

    def test_message_send_normalize_offline(self):
        payload = {
            "message": {
                "role": "ROLE_USER",
                "contextId": "ctx-1",
                "parts": [{"data": {
                    "skill": "normalize-companyfacts",
                    "cik": 320193,
                    "entityName": "Test Co",
                    "facts": {"us-gaap": {"Revenues": {"units": {"USD": [{"val": 100, "fy": 2025, "fp": "FY", "form": "10-K", "end": "2025-09-30", "filed": "2025-11-01"}]}}}},
                }}],
            }
        }
        r = self.client.post("/message:send", json=payload)
        self.assertEqual(r.status_code, 200)
        msg = r.json()["message"]
        self.assertEqual(msg["role"], "ROLE_AGENT")
        self.assertEqual(msg["contextId"], "ctx-1")
        self.assertEqual(msg["parts"][1]["data"]["entity_name"], "Test Co")

    def test_message_send_missing_input(self):
        r = self.client.post("/message:send", json={"message": {"role": "user", "parts": [{"data": {}}]}})
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["error"]["code"], -32602)


if __name__ == "__main__":
    unittest.main()
