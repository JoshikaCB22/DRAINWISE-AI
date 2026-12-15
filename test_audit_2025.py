import unittest
from audit_2025 import summarize


class ArchiveDates(unittest.TestCase):
    def test_keep_clocks_separate(self):
        days = summarize([], [("site", "2025-10-19Z", "2025-10-19T18:30:00Z")])
        self.assertEqual(days["2025-10-19"]["source"], {"site": 1})
        self.assertEqual(days["2025-10-19"]["day_offsets"], {1: 1})
        self.assertEqual(days["2025-10-20"]["combined_ist"], {"site": 1})
        self.assertFalse(days["2025-10-20"]["source"])

    def test_year_boundary_and_missing_times(self):
        days = summarize([], [("a", "2025-12-31Z", "2026-01-01T04:30:00Z"),
                              ("a", "2025-12-31Z", None)])
        self.assertEqual(list(days), ["2025-12-31"])
        self.assertEqual(days["2025-12-31"]["source"]["a"], 2)
        self.assertEqual(days["2025-12-31"]["day_offsets"], {1: 1})

    def test_rain_preserves_zero_and_repeats(self):
        days = summarize([("g", "2025-12-02Z", n) for n in (None, 0, 5, 5)], [])
        self.assertEqual(days["2025-12-02"]["rain"]["g"], [0, 5, 5])

    def test_missing_offset(self):
        with self.assertRaises(ValueError):
            summarize([], [("s", "2025-01-01Z", "2025-01-01T10:00:00")])
