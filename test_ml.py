import io
import json
import sqlite3
import unittest
from importlib.util import find_spec

from features import SCHEMA
from ml import FIELDS, examples, split, evaluate


def synthetic():
    return [dict(id=f"fixture-{year}-{i}", time=f"{year}-01-01T01:00:00+00:00",
                 area="Velachery" if i<12 else "Madipakkam", way=year*100+i, event=str(year), y=i%2,
                 x=[i%2, i, i+1, 5, -1, None, 20, 1, 75, 85])
            for year in (2001, 2002, 2003) for i in range(24)]


class Evidence(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA+"""
        INSERT INTO streets(id,area,snapshot,osm_way) VALUES ('x','A','v1',10);
        INSERT INTO periods VALUES ('fixture','2001-01-01','2001-01-01');
        INSERT INTO rainfall(area,end_utc,end_ist,precip_1h_mm,precip_3h_mm,precip_6h_mm)
        VALUES ('A','2001-01-01T00:00:00+00:00','2001-01-01T05:30:00+05:30',1,2,3),
               ('A','2001-01-01T01:00:00+00:00','2001-01-01T06:30:00+05:30',99,99,99);
        """)
        self.row = "x,v1,2001-01-01T01:00:00Z,dry,https://example.org/test,A,B,yes\n"

    def read(self, text):
        return examples(self.db, io.StringIO(",".join(FIELDS)+"\n"+text))

    def test_previous_hour_only(self):
        self.assertEqual(self.read(self.row)[0]["x"][:3], [1, 2, 3])

    def test_segment_identity_survives_feature_masking(self):
        for year, edge, missing in [(2001,0,0), (2023,1,0), (2023,0,1), (2023,0,0)]:
            with self.subTest(year=year, edge=edge, missing=missing):
                self.db.execute("UPDATE streets SET edge_window=?, channels_missing=?", (edge, missing))
                if year == 2023:
                    self.db.executescript("""UPDATE periods SET start_day=replace(start_day,'2001','2023'), end_day=replace(end_day,'2001','2023');
                    UPDATE rainfall SET end_utc=replace(end_utc,'2001','2023'), end_ist=replace(end_ist,'2001','2023');""")
                self.assertEqual(self.read(self.row.replace("2001", str(year)))[0]["id"], "x")

    def test_cover_year(self):
        self.db.execute("UPDATE streets SET built_up_pct=75, water_distance_m=42, edge_window=1")
        self.assertEqual(self.read(self.row)[0]["x"][-2:], [None,None])
        self.db.executescript("""UPDATE periods SET start_day=replace(start_day,'2001','2023'), end_day=replace(end_day,'2001','2023');
        UPDATE rainfall SET end_utc=replace(end_utc,'2001','2023'), end_ist=replace(end_ist,'2001','2023');""")
        self.assertEqual(self.read(self.row.replace("2001","2023"))[0]["x"][-4:], [None,None,75,42])

    def test_invalid_evidence(self):
        for row in [self.row*2, self.row.replace("dry","unknown"), self.row.replace(",B,",",a,"),
                    self.row.replace("v1","v2"), self.row.replace("yes","no"),
                    self.row.replace("01:00:00","01:30:00")]:
            with self.assertRaises(ValueError):
                self.read(row)

    def test_training_gate(self):
        for rows in [[], synthetic()[:48], [r for r in synthetic() if r["y"]]]:
            with self.assertRaises(ValueError):
                split(rows)

    def test_held_way(self):
        rows = synthetic()
        rows[0]["way"] = rows[-1]["way"]
        train, test = split(rows)
        self.assertEqual(len(train),47)
        self.assertFalse({r["way"] for r in train} & {r["way"] for r in test})

    def test_unseen_area_and_event(self):
        rows = synthetic()
        rows[12]["way"] = rows[0]["way"]
        train, test = split(rows, "Velachery")
        self.assertEqual(len(train), 23)
        self.assertEqual({r["area"] for r in train}, {"Madipakkam"})
        self.assertEqual({r["event"] for r in train}, {"2001", "2002"})
        self.assertEqual({(r["event"], r["area"]) for r in test}, {("2003","Velachery")})
        with self.assertRaises(ValueError):
            split(rows, "Pallikaranai")

    @unittest.skipUnless(all(find_spec(m) for m in ("sklearn","shap","xgboost")), "optional ML packages")
    def test_synthetic_evaluation(self):
        result = evaluate(*split(synthetic()), synthetic=True)
        json.dumps(result, allow_nan=False)
        self.assertEqual(result["training_prevalence_baseline"]["roc_auc"], .5)
        self.assertAlmostEqual(result["training_prevalence_baseline"]["f1"], 2/3)
        for name in ("random_forest","xgboost"):
            for key in ("f1", "roc_auc", "pr_auc"):
                self.assertTrue(0 <= result[name]["metrics"][key] <= 1)
        self.assertIn("SYNTHETIC",result["mode"])
        for model in ("random_forest","xgboost"):
            self.assertEqual(len(result[model]["observations"]),24)
            self.assertEqual(len(result[model]["observations"][0]["contributions"]),10)
