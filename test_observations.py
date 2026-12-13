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
        as_user(self,"staff","officer")
        report = self.client.get(url).json()["readiness"]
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
