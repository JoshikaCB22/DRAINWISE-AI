import unittest
from datetime import date, datetime, timedelta

from rainfall import process, totals, POINTS


class Rainfall(unittest.TestCase):
    def test_trailing(self):
        rows = list(totals([1, 2, 3, 4, 5, 6, 10]))
        self.assertIsNone(rows[4]["precip_6h_mm"])
        self.assertEqual(list(rows[5].values()), [6, 15, 21])
        self.assertEqual(rows[6]["precip_6h_mm"], 30)

    def test_missing(self):
        rows = list(totals([None] + [0]*6))
        self.assertEqual(list(rows[3].values()), [0, 0, None])
        self.assertEqual(rows[-1]["precip_6h_mm"], 0)

    def test_invalid(self):
        for value in [-1, True, float("nan"), float("inf"), "1"]:
            with self.assertRaises(ValueError):
                list(totals([value]))

    def test_timezone_and_continuity(self):
        day = date(2023, 12, 3)
        times = [(datetime(2023, 12, 2)+timedelta(hours=i)).isoformat(timespec="minutes")
                 for i in range(48)]
        payload = [dict(latitude=lat, longitude=lon, utc_offset_seconds=0,
                        hourly_units=dict(precipitation="mm"),
                        hourly=dict(time=times, precipitation=[i]*48))
                   for i, (lat, lon) in enumerate(POINTS.values(), 1)]
        rows = list(process(payload, day, day))
        self.assertEqual(len(rows), 72)
        self.assertEqual(rows[0]["end_ist"], "2023-12-03T00:30:00+05:30")
        self.assertEqual(rows[23]["end_ist"], "2023-12-03T23:30:00+05:30")
        self.assertEqual([r["precip_6h_mm"] for r in rows[::24]], [6, 12, 18])
        times[5] = times[4]
        with self.assertRaises(ValueError):
            list(process(payload, day, day))
