import unittest

from audit_sensors import coverage, locate


class SensorAudit(unittest.TestCase):
    def test_registry_coordinates(self):
        self.assertEqual(locate(12.92469, 80.20542), ["Pallikaranai"])
        self.assertEqual(locate(12.96254, 80.19841), ["Madipakkam"])
        self.assertEqual(locate(12.9852, 80.223), ["Velachery"])
        self.assertEqual(locate(12.99, 80.1983), [])
        self.assertEqual(locate(None, None), [])

    def test_source_date_endpoints(self):
        events = [dict(storm="a", start="2021-01-05", end="2021-01-07")]
        days = {"2021-01-05": 4, "2021-01-07": 2, "2021-01-08": 9}
        self.assertEqual(coverage(days, events), {"a": 6})
        self.assertEqual(coverage({}, events), {"a": 0})
