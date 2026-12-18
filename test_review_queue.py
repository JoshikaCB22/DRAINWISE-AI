import csv
import io
import unittest
from review_queue import write_queue


class Queue(unittest.TestCase):
    def test_preserves_reports_without_making_labels(self):
        base = dict(area="A", storm="B", report_date="2024-10-15", source="https://example.org")
        candidates = [dict(id=str(i), snapshot="v1") for i in range(2)]
        rows = [dict(base, road=name, candidates=items) for name, items in
                [("", []), ("=formula", []), ("Two", candidates), ("One", candidates[:1])]]
        stream = io.StringIO()
        write_queue(rows, stream)
        result = list(csv.DictReader(io.StringIO(stream.getvalue())))
        self.assertEqual([r["Road"] for r in result], ["One", "Two", "'=formula", ""])
        self.assertEqual(result[1]["Candidate count"], "2")
        self.assertIn("1 @ v1", result[1]["Possible segments and map snapshots"])
        self.assertFalse({"outcome", "observed_utc"} & result[0].keys())
