import unittest
from audit_scene_matches import match_scenes

class SceneMatches(unittest.TestCase):
    report = dict(storm="S", report_date="2024-10-15", source="https://example.org",
                  candidates=[dict(id="road", snapshot="v1")])
    sample = dict(event="S", segment="road", snapshot="v1", scene="A", scl="8",
                  acquired_ist="2024-10-16T10:45:00+05:30")

    def result(self, *samples):
        return next(match_scenes([self.report], samples))

    def test_stale_or_other_storm(self):
        row = self.result(self.sample | dict(snapshot="v2"), self.sample | dict(event="T"))
        self.assertEqual(row["scenes"], 0)
        self.assertIsNone(row["cloud_only"])

    def test_duplicate_cloud(self):
        row = self.result(self.sample, self.sample)
        self.assertEqual(row["scenes"], 1)
        self.assertTrue(row["cloud_only"])
        self.assertFalse(row["same_publication_date"])

    def test_water_is_only_a_review_candidate(self):
        row = self.result(self.sample, self.sample | dict(scene="B", scl="6",
                          acquired_ist="2024-10-15T10:45:00+05:30"))
        self.assertTrue(row["same_publication_date"])
        self.assertFalse(row["cloud_only"])
        self.assertIn("water_review", row["scene_classes"])
        self.assertNotIn("outcome", row)

    def test_conflicting_records_and_timestamp(self):
        for change in [dict(scl="6"), dict(acquired_ist="2024-10-16T10:45:00")]:
            with self.assertRaises(ValueError):
                self.result(self.sample, self.sample | change)
