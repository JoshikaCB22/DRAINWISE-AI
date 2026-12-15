from datetime import datetime
import unittest

from audit_crowd import audit


class Coverage(unittest.TestCase):
    def test_local_dates_and_coordinates(self):
        event = dict(storm="oct", start="2024-10-14", end="2024-10-16")
        point = "POINT(80.22 12.98)"
        rows = [(datetime.fromisoformat(t + "+00:00"), point) for t in
                ["2024-10-13T18:29", "2024-10-13T18:30", "2024-10-16T18:29", "2024-10-16T18:30"]]
        rows.append((rows[1][0], "POINT(12.98 80.22)"))
        result = audit(rows, [event])
        self.assertEqual(result["in_any_pilot"], 4)
        self.assertEqual(result["both"], 2)
        self.assertEqual(result["by_event"]["oct"]["Velachery"], 2)
        self.assertEqual(result["by_event"]["oct"]["all_locations"], 3)

    def test_unusable_records(self):
        result = audit([(None, None), (datetime(2024, 10, 15), "POINT(80.22 12.98)"),
                        (datetime.fromisoformat("2024-10-15T12:00+00:00"), "POINT(nan 13)")], [])
        self.assertEqual(result["invalid"], 3)
        self.assertEqual(result["in_any_pilot"], 0)
