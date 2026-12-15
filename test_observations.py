from auth_fixture import as_user
import base64
import io
import json
import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient
from PIL import Image
from api import app
from features import SCHEMA
from ml import examples

BASE = "/api/observations"


class EvidenceRegister(unittest.TestCase):
    def setUp(self):
        as_user(self)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        intake = patch("observations.accounts.intake", return_value=True)
        intake.start()
        self.addCleanup(intake.stop)
        override = patch("observations.DATA", self.root)
        override.start()
        self.addCleanup(override.stop)
        f = dict(id="Velachery/1/0", properties=dict(kind="road", snapshot="v1"))
        (self.root/"Velachery.terrain.geojson").write_text(json.dumps(dict(features=[f])))
        self.item = dict(segment_id=f["id"], snapshot="v1", outcome="dry",
                         observed_utc="2021-01-05T06:30:00+05:30", source_url="https://example.org")
        self.db = sqlite3.connect(self.root/"features.sqlite")
        self.addCleanup(self.db.close)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA+"""
          INSERT INTO streets(id,area,snapshot,osm_way) VALUES ('Velachery/1/0','A','v1',1);
          INSERT INTO periods VALUES ('fixture','2021-01-05','2021-01-05');
          INSERT INTO rainfall(area,end_utc,end_ist,precip_1h_mm,precip_3h_mm,precip_6h_mm)
          VALUES ('A','2021-01-05T00:00:00+00:00','2021-01-05T05:30:00+05:30',1,2,3),
                 ('A','2021-01-05T01:00:00+00:00','2021-01-05T06:30:00+05:30',3,4,5);
        """)

    def submit(self, **kwargs):
        as_user(self)
        return self.client.post(BASE,json=self.item | kwargs).status_code

    def decide(self, who, stage, action="approve"):
        as_user(self,who)
        return self.client.post(BASE+"/1/review",json=dict(stage=stage,
            action=action, geometry_checked=True)).status_code

    def test_historical_leads_are_area_scoped_and_read_only(self):
        self.db.executescript("""
          INSERT INTO reports VALUES
            (1,'Velachery','fixture','2021-01-05','Road','https://example.org','needs_review'),
            (2,'Velachery','fixture','2021-01-04','','https://example.org','area_only'),
            (3,'Madipakkam','fixture','2021-01-04','','https://example.org','area_only');
          INSERT INTO review VALUES (1,'Velachery/1/0','v1','Velachery');
        """)
        url = BASE + "/historical?area="
        first, second = self.client.get(url+"Velachery").json()
        self.assertEqual(first["candidates"], [{"id":"Velachery/1/0", "snapshot":"v1"}])
        self.assertEqual(second["candidates"], [])
        self.assertNotIn("outcome", first)
        self.assertNotIn("observed_utc", first)
        self.assertEqual(self.client.get(url+"other").status_code, 400)
        self.assertEqual(self.client.get(BASE).json(), [])

    def test_export(self):
        self.assertEqual(self.submit(),201)
        self.assertEqual(self.submit(outcome="flooded"),409)
        self.assertEqual(self.decide("Amy","pending"),200)
        self.assertEqual(self.decide("amy","reviewed"),409)
        self.assertEqual(self.client.get(BASE+"/labels.csv").status_code,409)
        self.assertEqual(self.decide("Sam","reviewed"),200)
        self.assertTrue(self.client.get(BASE).json()[0]["eligible"])
        report = self.client.get(BASE+"/review-queue").json()["readiness"]
        self.assertEqual(report["test"]["dry"],1)
        self.assertFalse(report["ready"])
        result = self.client.get(BASE+"/labels.csv")
        self.assertEqual(examples(self.db,io.StringIO(result.text))[0]["y"],0)
        self.assertEqual(self.decide("Ann","reviewed","reject"),409)

    def test_rejection(self):
        self.submit()
        self.assertEqual(self.decide("Amy","pending","reject"),200)
        self.assertEqual(self.submit(),201)
        self.assertEqual(self.client.get(BASE+"/labels.csv").status_code,409)

    def test_bad_input(self):
        for patch_data in [dict(depth_cm=1),dict(source_url=None),dict(photo="invalid"),
                           dict(source_url="http://example.org"),dict(observed_utc="2100-01-01T00:00Z")]:
            self.assertEqual(self.submit(**patch_data),422)
        self.assertEqual(self.submit(snapshot="old"),409)

    def test_photo_only(self):
        photo = io.BytesIO()
        Image.new("RGB",(8,8)).save(photo,"PNG")
        self.assertEqual(self.submit(photo=base64.b64encode(photo.getvalue()).decode(),source_url=None),201)
        self.assertEqual(self.client.get(BASE+"/1/photo").headers["content-type"],"image/jpeg")
        self.decide("Amy","pending")
        self.decide("Sam","reviewed")
        self.assertIn("HTTPS",self.client.get(BASE).json()[0]["eligibility"])
        self.assertEqual(self.client.get(BASE+"/labels.csv").status_code,409)

    def test_queue_access_and_pending(self):
        self.submit()
        url = BASE+"/review-queue"
        as_user(self,"field","investigator")
        self.assertEqual(self.client.get(url).status_code,403)
        self.assertEqual(self.client.get(BASE+"/quality").status_code, 403)
        as_user(self,"staff","officer")
        report = self.client.get(url).json()["readiness"]
        self.assertEqual(self.client.get(BASE+"/quality").json(), report)
        self.assertNotIn("rows", report)
        self.assertEqual(report["pending"],1)
        self.assertFalse(report["ready"])
        self.assertEqual(report["eligible"],0)

    def test_readiness_gates(self):
        from observations import readiness
        from test_ml import synthetic
        samples = synthetic()
        samples[0]["way"] = samples[-1]["way"]
        rows = [dict(status="approved",eligible=True,sample=r) for r in samples]
        report = readiness(rows)
        self.assertTrue(report["ready"])
        self.assertEqual(report["held_event"],"2003")
        self.assertEqual(report["withheld"],1)
        self.assertEqual(report["train"],dict(events=2,dry=23,flooded=24))
        self.assertFalse(readiness(rows[:48])["ready"])
        self.assertFalse(readiness(rows[::2])["ready"])
        rows.append(dict(status="approved",eligible=False,conflict=True,eligibility="Overlap"))
        report = readiness(rows)
        self.assertFalse(report["ready"])
        self.assertEqual(report["exclusions"],{"Overlap":1})

    def test_collection_plan(self):
        from observations import collection_plan
        from ml import partition
        periods = [dict(storm=str(i), start_day=str(i)) for i in (4,3,2,1)]
        def plan(*rows):
            samples = [dict(event=str(e), time=str(e), way=w, y=y) for e,w,y in rows]
            return collection_plan(periods, samples, *partition(samples))
        empty = plan()
        self.assertEqual(empty["minimum"], 4)
        self.assertEqual(empty["available"], ["1","2","3"])
        self.assertEqual(empty["target"], "4")
        early = plan((1,1,0), (2,2,1))
        self.assertTrue(early["proposed"])
        self.assertEqual(early["minimum"], 2)
        shared = plan((1,1,0), (2,2,1), (3,2,1))
        self.assertFalse(shared["proposed"])
        self.assertEqual(shared["training"], ["flooded"])
        self.assertEqual(shared["testing"], ["dry"])
        self.assertEqual(shared["available"], ["2"])
        self.assertEqual(shared["minimum"], 2)
        self.assertEqual(plan((1,1,0),(2,2,1),(4,3,1),(4,4,0))["minimum"], 0)
        self.assertEqual(collection_plan(periods[:2], [], [], [])["extra_events"], 1)
        self.assertIsNone(collection_plan(None, [], [], []))

    def test_csv_import(self):
        url = BASE+"/import"
        header = "segment_id,snapshot,observed_utc,outcome,source_url,depth_cm\n"
        row = "Velachery/1/0,v1,2021-01-05T01:00Z,dry,https://example.org,0\n"
        second = row.replace("01:00Z","02:00Z").replace("dry","flooded").replace(",0\n",",\n")
        def send(content, commit=True):
            return self.client.post(url,json=dict(content=header+content,commit=commit))
        self.assertEqual(len(send(row+second,False).json()["preview"]),2)
        for bad in (row.replace("01:00Z","06:30+05:30"),row.replace("v1","old"),
                    row.replace("https","http"),row.replace("dry","flooded"),row.replace("Z","")):
            result = send(row+bad).json()
            self.assertEqual(result["saved"],0)
            self.assertEqual(result["errors"][0][0],3)
        self.assertEqual(self.client.get(BASE).json(),[])
        self.assertEqual(send(row+second).json()["saved"],2)
        self.assertEqual(send(row).json()["saved"],0)
        self.assertEqual([r["status"] for r in self.client.get(BASE).json()],["pending"]*2)
        self.assertEqual(self.decide("fixture","pending"),409)
        self.assertEqual(send(row*501).status_code,422)
        with patch("observations.accounts.intake",return_value=False):
            self.assertEqual(send(row).status_code,409)
        for role in ("officer","investigator"):
            as_user(self,"staff",role)
            self.assertEqual(send(row).status_code,403)

    def test_matrix_empty_ist_and_exclusions(self):
        def matrix():
            return self.client.get(BASE+"/review-queue").json()["readiness"]["matrix"]
        self.assertEqual(len(matrix()),3)
        self.assertTrue(all(c["total"]==0 for c in matrix()))
        self.assertEqual(self.submit(observed_utc="2021-01-04T19:00Z"),201)
        self.assertEqual(matrix()[0]["pending"],1)
        self.decide("amy","pending")
        self.assertEqual(matrix()[0]["reviewed"],1)
        self.decide("sam","reviewed")
        first=matrix()[0]
        self.assertEqual(first["event"],"fixture")
        self.assertEqual(first["approved"],1)
        self.assertIn("Missing observation or prior rainfall hour in the same event",first["exclusions"])
        self.submit(observed_utc="2021-01-06T01:00Z")
        self.assertIsNone(matrix()[-1]["event"])
        self.assertEqual(matrix()[-1]["pending"],1)

    def test_matrix_reconciles_with_split(self):
        from observations import readiness
        from test_ml import synthetic
        samples=synthetic()
        samples[0]["way"]=samples[-1]["way"]
        periods=[dict(storm=str(y),start_day=f"{y}-01-01",end_day=f"{y}-01-01")
                 for y in range(2001,2004)]
        rows=[dict(status="approved",eligible=True,sample=s,observed_utc=s["time"],
                   segment_id=s["area"]+"/1/0") for s in samples]
        report=readiness(rows,periods)
        cells=report["matrix"]
        self.assertEqual(len(cells),9)
        for key in ("train","test"):
            self.assertEqual(sum(c[key] for c in cells),report[key]["dry"]+report[key]["flooded"])
        self.assertEqual(sum(c["withheld"] for c in cells),1)
        self.assertEqual(sum(c["dry"]+c["flooded"] for c in cells),report["eligible"])
        self.assertEqual(cells[0]["ways"],12)
        self.assertEqual(cells[0]["withheld"],1)
