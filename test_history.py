import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from history import review


class Reports(unittest.TestCase):
    row = dict(area="Madipakkam", road="", storm="test", report_date="2023-12-05",
               source="https://example.org/test")

    def test_area_only(self):
        self.assertEqual(review([self.row], Path())[0]["candidates"], [])

    def test_duplicate_and_date(self):
        for rows in [[self.row]*2, [dict(self.row, report_date="2023-02-30")]]:
            with self.assertRaises(ValueError):
                review(rows, Path())

    def test_publication_window(self):
        from datetime import date
        periods = {"test": (date(2023,12,5), date(2023,12,7))}
        for day in ("05", "07"):
            review([dict(self.row, report_date="2023-12-"+day)], Path(), periods)
        for row in [dict(self.row, storm="missing"), dict(self.row, report_date="2023-12-11")]:
            with self.assertRaises(ValueError):
                review([row], Path(), periods)

    def test_candidates(self):
        with TemporaryDirectory() as folder:
            props = dict(area="Madipakkam", name="Bazaar Road", snapshot="test")
            features = [dict(id=i, properties=dict(props, kind=k))
                        for i, k in enumerate(["road", "channel", "road"])]
            Path(folder, "Madipakkam.geojson").write_text(json.dumps(dict(features=features)))
            a, b = review([dict(self.row, road=r) for r in ["bazaar  ROAD", "Bazaar"]], Path(folder))
            self.assertEqual(a["status"], "needs_review")
            self.assertEqual([c["id"] for c in a["candidates"]], [0, 2])
            self.assertEqual(b["status"], "unmatched")

    def test_public_leads_stay_separate_from_labels(self):
        import csv
        root = Path(__file__).parent
        with (root/"events.csv").open() as stream:
            windows = {r["storm"]:r for r in csv.DictReader(stream)}
        with (root/"reports.csv").open() as stream:
            reader = csv.DictReader(stream)
            self.assertEqual(reader.fieldnames, ["storm","report_date","area","road","source"])
            rows = list(reader)
        with TemporaryDirectory() as folder:
            for area in {r["area"] for r in rows}:
                Path(folder,area+".geojson").write_text('{"features":[]}')
            results = review(rows,Path(folder))
        for lead in results:
            window = windows[lead["storm"]]
            self.assertTrue(window["start"] <= lead["report_date"] <= window["end"])
            self.assertNotIn("outcome",lead)
            self.assertNotIn("observed_utc",lead)
