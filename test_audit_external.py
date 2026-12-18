import csv
import io
import unittest
from audit_external import audit, HEADER


def check(*changes):
    data = io.StringIO()
    writer = csv.DictWriter(data, fieldnames=HEADER)
    writer.writeheader()
    base = dict(city="Delhi", storm="sample", segment_id="A", snapshot="map1",
                observed_utc="2024-07-01T02:00:00Z", outcome="flooded",
                source_url="https://example.org/photo", reviewer="one",
                independent_verifier="two", geometry_checked="yes")
    for change in changes:
        writer.writerow(base | change)
    data.seek(0)
    return audit(data)


class ExternalAudit(unittest.TestCase):
    def test_cities_stay_separate(self):
        result = check({}, dict(city="Mumbai", outcome="dry"))
        self.assertFalse(result["cities"]["delhi"]["both_classes"])
        self.assertEqual(result["cities"]["mumbai"]["flooded"], 0)

    def test_both_outcomes(self):
        result = check({}, dict(segment_id="B", outcome="dry"))
        self.assertTrue(result["cities"]["delhi"]["both_classes"])

    def test_conflicting_hour_excludes_both(self):
        result = check({}, dict(outcome="dry", observed_utc="2024-07-01T02:00:00+00:00"))
        self.assertEqual(result["cities"], {})
        self.assertEqual(len(result["issues"]), 2)

    def test_reject_incomplete_or_local_records(self):
        for change in [dict(city=" Chennai "), dict(outcome="unknown"), dict(reviewer="TWO"),
                       dict(geometry_checked="no"), dict(observed_utc="2024-07-01T02:30:00Z"),
                       dict(source_url=""), dict(source_url="http://example.org")]:
            self.assertTrue(check(change)["issues"])
