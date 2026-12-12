import io
import math
import sqlite3
import unittest

from features import SCHEMA, WINDOWS, midpoint, proximity, rain_rows


class Features(unittest.TestCase):
    def test_midpoint_follows_bend(self):
        self.assertEqual(midpoint([(0, 0), (1, 0), (1, 3)]), (1, 1))

    def test_circle_clip(self):
        distance, density = proximity((0, 0), [((-500, 150), (500, 150))])
        self.assertEqual(distance, 150)
        self.assertAlmostEqual(density, .4/(math.pi*.25**2), places=5)
        self.assertEqual(proximity((0, 0), [((300, 400), (500, 400))]), (500, 0))
        self.assertEqual(proximity((0, 0), []), (None, None))

    def test_missing_hour(self):
        header = "area,end_utc,end_ist,model,grid_lat,grid_lon,precip_1h_mm,precip_3h_mm,precip_6h_mm\n"
        rows = [a+",2023-12-03T00:00+00:00,2023-12-03T05:30+05:30,ERA5,13,80,0,,\n"
                for a in WINDOWS]
        self.assertEqual(list(rain_rows(io.StringIO(header+"".join(rows))))[0][-3:], (0, None, None))
        with self.assertRaises(ValueError):
            list(rain_rows(io.StringIO(header+"".join(rows[1:]))))

    def test_review_isolation(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.executescript("PRAGMA foreign_keys=ON;"+SCHEMA)
        db.execute("INSERT INTO streets(id, area, snapshot) VALUES ('x','A','v1')")
        db.execute("INSERT INTO rainfall(area,end_utc) VALUES ('A','t'),('B','t')")
        for n in (1, 2):
            db.execute("INSERT INTO reports(report_id) VALUES (?)", (n,))
            db.execute("INSERT INTO review VALUES (?, 'x','v1','A')", (n,))
        with self.assertRaises(sqlite3.IntegrityError):
            db.execute("UPDATE review SET snapshot='old'")
        self.assertEqual(db.execute("SELECT count(*) FROM street_hour").fetchone()[0], 1)
