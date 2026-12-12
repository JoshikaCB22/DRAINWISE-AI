import io
import sqlite3
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from features import SCHEMA, WINDOWS, import_events


class Events(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript(SCHEMA)
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.folder = Path(directory.name)
        self.manifest = "storm,start,end\na,2021-01-01,2021-01-01\n"

    def write_day(self, day, hours=24):
        lines = ["area,end_utc,end_ist,model,grid_lat,grid_lon,precip_1h_mm,precip_3h_mm,precip_6h_mm"]
        for area in WINDOWS:
            for i in range(hours):
                t = datetime(2021, 1, day, i, 30, tzinfo=timezone(timedelta(hours=5, minutes=30)))
                lines.append(f"{area},{t.astimezone(timezone.utc).isoformat()},{t.isoformat()},ERA5,13,80,0,0,0")
        (self.folder/f"rain_{t.date()}_{t.date()}.csv").write_text("\n".join(lines))

    def test_separate_storms(self):
        self.write_day(1)
        self.write_day(3)
        import_events(self.db, self.folder, io.StringIO(self.manifest+"b,2021-01-03,2021-01-03\n"))
        self.db.execute("INSERT INTO streets(id,area,snapshot) VALUES ('x','Madipakkam','v1')")
        self.assertEqual(self.db.execute("SELECT storm,count(*) FROM street_hour GROUP BY storm ORDER BY storm").fetchall(),
                         [("a", 24), ("b", 24)])

    def test_overlap(self):
        self.write_day(1)
        with self.assertRaisesRegex(ValueError, "overlapping"):
            import_events(self.db, self.folder, io.StringIO(self.manifest+"b,2021-01-01,2021-01-02\n"))

    def test_partial_day(self):
        self.write_day(1, 23)
        with self.assertRaisesRegex(ValueError, "coverage"):
            import_events(self.db, self.folder, io.StringIO(self.manifest))
