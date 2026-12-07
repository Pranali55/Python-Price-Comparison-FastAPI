import os
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient

os.environ["DATABASE_URL"] = "sqlite:///./test_price_comparison.db"
# Import after setting the test DB URL.
from app.main import app

class ApiTests(unittest.TestCase):
    def test_health(self):
        with TestClient(app) as client:
            response = client.get("/health")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["status"], "ok")

    def test_demo_endpoint(self):
        with TestClient(app) as client:
            response = client.post("/api/demo")
            self.assertEqual(response.status_code, 200)
            self.assertGreaterEqual(response.json()["offers_created"], 1)

if __name__ == "__main__":
    unittest.main()
