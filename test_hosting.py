import os
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from api import app


@patch.dict(os.environ, {"RAILWAY_PUBLIC_DOMAIN": "pilot.example.org"})
class Hosting(unittest.TestCase):
    def test_origin(self):
        with TestClient(app, base_url="https://pilot.example.org") as client:
            self.assertEqual(client.get("/api/areas", headers={"host":"other.example.org"}).status_code, 403)
            for origin in ("https://other.example.org", "http://pilot.example.org", "null"):
                self.assertEqual(client.post("/api/login", headers={"origin":origin}).status_code, 403)
            self.assertNotEqual(client.get("/health", headers={"host":"healthcheck.railway.app"}).status_code, 403)

    def test_session(self):
        import accounts
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as directory, patch.object(accounts, "DB", Path(directory)/"accounts.sqlite"), patch.object(accounts, "_setup", None):
            url = "https://pilot.example.org"
            with TestClient(app, base_url=url, headers={"origin":url}) as client:
                password = "temporary-test-only"
                result = client.post("/api/setup", json=dict(code=accounts.enable_setup(), password=password))
                self.assertEqual(result.status_code, 200)
                login = client.post("/api/login", json=dict(name="admin", password=password))
                self.assertIn("Secure", login.headers["set-cookie"])
                self.assertEqual(client.get("/api/areas").status_code, 200)
