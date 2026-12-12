from auth_fixture import as_user
import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from fastapi.testclient import TestClient
from api import app
from weather import parse


class Weather(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2024, 1, 1, 18, 26, tzinfo=timezone.utc)
        self.raw = dict(current=dict(time="2024-01-01T18:15", interval=900, precipitation=0),
                        utc_offset_seconds=0, current_units=dict(interval="seconds", precipitation="mm"),
                        hourly_units=dict(precipitation="mm"),
                        hourly=dict(time=[f"2024-01-01T{i}:00" for i in range(18, 24)]
                                    + ["2024-01-02T00:00"], precipitation=list(range(7))))

    def test_midnight(self):
        result = parse(self.raw, self.now)
        self.assertEqual(result["mm"], 0)
        self.assertEqual(result["hours"][0]["end"], "2024-01-02T00:30:00+05:30")
        self.assertEqual([h["mm"] for h in result["hours"]], list(range(1, 7)))

    def test_stale_or_future(self):
        for stamp in ["2024-01-01T17:30", "2024-01-01T18:30"]:
            self.raw["current"]["time"] = stamp
            with self.assertRaises(ValueError):
                parse(self.raw, self.now)

    def test_missing_and_invalid(self):
        for mm in [None, -1, float("nan"), True]:
            self.raw["hourly"]["precipitation"][1] = mm
            with self.assertRaises(ValueError):
                parse(self.raw, self.now)

    def test_outage(self):
        as_user(self)
        with patch("api.get_weather", side_effect=TimeoutError()), TestClient(app) as client:
            self.assertEqual(client.get("/api/weather/unknown").status_code, 404)
            self.assertEqual(client.get("/api/weather/Velachery").status_code, 503)
            self.assertEqual(client.get("/api/areas").status_code, 200)
