import unittest

from satellite import inventory
from visibility import classify


class Satellite(unittest.TestCase):
    event = dict(storm="test", start="2023-12-03", end="2023-12-07")

    def test_ist_boundaries_and_duplicates(self):
        def item(stamp):
            return dict(collection="sentinel-2-l2a", id=stamp, bbox=[],
                        properties=dict(datetime=stamp), links=[dict(rel="self", href="test")])
        a, b = item("2023-12-02T18:30:00Z"), item("2023-12-07T18:30:00Z")
        payload = dict(features=[a, a, b], numberMatched=3, links=[dict(rel="next")])
        scenes = inventory(self.event, payload)["scenes"]
        self.assertEqual(len(scenes), 1)
        self.assertEqual(scenes[0]["acquired_ist"], "2023-12-03T00:00:00+05:30")

    def test_truncated_page(self):
        with self.assertRaises(ValueError):
            inventory(self.event, dict(features=[], numberMatched=1, links=[]))

    def test_ambiguous_pixels(self):
        self.assertEqual(classify(6), "water_review")
        self.assertEqual(classify(5), "land_review")
        for value in (None, 0, 3, 7, 9, 10):
            self.assertIn(classify(value), ("other_unknown", "cloud"))
        with self.assertRaises(ValueError):
            classify(99)

    def test_radar_window(self):
        from datetime import timedelta
        from radar import interval, phase, bounds
        start, stop = interval(self.event)
        left, right = bounds(self.event)
        self.assertEqual(phase(self.event,left),"before")
        self.assertEqual(phase(self.event,start),"during")
        self.assertEqual(phase(self.event,stop-timedelta(seconds=1)),"during")
        self.assertEqual(phase(self.event,stop),"after")
        self.assertIsNone(phase(self.event,right))
        with self.assertRaises(ValueError):
            phase(self.event,start.replace(tzinfo=None))

    def test_radar_footprint(self):
        from importlib.util import find_spec
        if not find_spec("shapely"):
            self.skipTest("Install optional shapely for radar geometry")
        from radar import coverage
        from shapely.geometry import box, mapping
        result = coverage(mapping(box(80.19,12.92,80.24,12.96)))
        self.assertEqual(result,dict(Pallikaranai="full",Madipakkam="partial",Velachery="none"))

    def test_incomplete_radar_search(self):
        from radar import audit
        with self.assertRaises(ValueError):
            audit(self.event,"sentinel-1-rtc",dict(features=[],links=[dict(rel="next")]))
