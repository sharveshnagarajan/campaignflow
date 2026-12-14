import unittest
from fastapi.testclient import TestClient
from backend.app import app

class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_health(self):
        self.assertEqual(self.client.get("/api/v1/health").json(), {"status": "ok"})

    def test_quality(self):
        result = self.client.post("/api/v1/quality", json={})
        self.assertEqual(result.status_code, 200)
        self.assertFalse(result.json()["valid"])

    def test_reject_extra(self):
        self.assertEqual(self.client.post("/api/v1/quality", json={"unknown": 1}).status_code, 422)
