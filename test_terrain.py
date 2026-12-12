import unittest

from terrain import cell, metrics


class Terrain(unittest.TestCase):
    def test_registration(self):
        self.assertEqual(cell(80.25, 12.95), (900, 180))
        self.assertEqual(cell(80, 13), (0, 0))

    def test_short_low(self):
        row = metrics([(80.25, 12.95), (80.25001, 12.95)],
                      lambda p: 3 if p == (900, 180) else 5)
        self.assertTrue(row["low_candidate"])
        self.assertIsNone(row["grade_pct"])
        self.assertEqual(row["cells"], 1)

    def test_slope_and_reversal(self):
        line = [(80.25, 12.95), (80.25, 12.949)]
        for path in (line, line[::-1]):
            row = metrics(path, lambda p: p[1]-180)
            self.assertAlmostEqual(row["grade_pct"], 3.597, places=2)
            self.assertEqual(row["relative_m"], 0)
        self.assertIsNone(metrics(line + [line[0]], lambda p: 2)["grade_pct"])

    def test_missing(self):
        line = [(80.25, 12.95), (80.25, 12.949)]
        self.assertIsNone(metrics(line, lambda p: None)["surface_m"])
        row = metrics(line, lambda p: 0 if p[0] == 900 else None)
        self.assertEqual(row["surface_m"], 0)
        self.assertIsNone(row["low_candidate"])
        with self.assertRaises(ValueError):
            metrics([line[0]]*2, lambda p: 0)
