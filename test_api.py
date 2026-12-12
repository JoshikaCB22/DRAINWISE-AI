from auth_fixture import as_user
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient

from api import app


class DashboardAPI(unittest.TestCase):
    def setUp(self):
        as_user(self)
        settings = patch("accounts.dataset_settings",return_value={k:True for k in ["jan2021","nov2021","michaung","oct2024"]})
        settings.start()
        self.addCleanup(settings.stop)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def test_areas(self):
        self.assertEqual(len(self.client.get("/api/areas").json()), 3)
        for endpoint in ("map", "rain"):
            self.assertEqual(self.client.get(f"/api/{endpoint}/unknown").status_code, 404)

    def test_missing_data(self):
        with TemporaryDirectory() as folder, patch("api.DATA", Path(folder)):
            for endpoint in ("map", "rain"):
                self.assertEqual(self.client.get(f"/api/{endpoint}/Velachery").status_code, 503)

    def test_missing_is_not_zero(self):
        with TemporaryDirectory() as folder, patch("api.DATA", Path(folder)):
            (Path(folder)/"rain_2023-12-03_2023-12-07.csv").write_text(
                "area,end_ist,precip_1h_mm,precip_3h_mm,precip_6h_mm\n"
                "Velachery,2023-12-03T00:30:00+05:30,0,,\n")
            result = self.client.get("/api/rain/Velachery").json()
            self.assertEqual(result[0]["hours"][0]["mm"], [0, None, None])
