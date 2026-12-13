import json
import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient
import accounts
from api import app
from auth_fixture import as_user

BASE = "/api/inspections"


class Inspections(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        for key,value in [("accounts.DB",root/"accounts.sqlite"),("observations.DATA",root)]:
            context = patch(key,value)
            context.start()
            self.addCleanup(context.stop)
        clock = patch("inspections.today",return_value=date(2026,12,13))
        self.clock = clock.start()
        self.addCleanup(clock.stop)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        with accounts.store() as db:
            db.executemany("INSERT INTO users(name,role,active) VALUES (?,'officer',?)",
                           [('sam',1),('alex',1),('inactive',0)])
        feature = dict(id="Velachery/1/0",properties=dict(kind="road",snapshot="v1"),
                       geometry=dict(type="LineString",coordinates=[[80,13],[80.1,13]]))
        (root/"Velachery.terrain.geojson").write_text(json.dumps(dict(features=[feature])))
        self.item=dict(segment=feature["id"],snapshot="v1",officer="sam",due="2026-12-13")
        as_user(self)

    def post(self,path="",**body):
        return self.client.post(BASE+path,json=body).status_code

    def rows(self):
        return self.client.get(BASE).json()["rows"]

    def test_validation(self):
        for changes in [dict(officer="inactive"),dict(officer="unknown"),dict(due="2026-12-12")]:
            self.assertEqual(self.post(**(self.item|changes)),422)
        self.assertEqual(self.post(**(self.item|dict(snapshot="old"))),409)
        self.assertEqual(self.post(**self.item),201)
        self.assertEqual(self.post(**self.item),409)
        as_user(self,"field","investigator")
        self.assertEqual(self.client.get(BASE).status_code,403)
        self.assertEqual(self.post(**self.item),403)

    def test_assignment(self):
        self.assertEqual(self.post(**self.item),201)
        self.assertFalse(self.rows()[0]["overdue"])
        self.clock.return_value=date(2026,12,14)
        self.assertTrue(self.rows()[0]["overdue"])
        as_user(self,"alex","officer")
        self.assertEqual(self.rows(),[])
        self.assertEqual(self.post("/1/action",version=1,action="start"),409)
        as_user(self,"sam","officer")
        self.assertEqual(self.post(**self.item),403)
        self.assertEqual(self.post("/1/action",version=1,action="start"),200)
        self.assertEqual(self.post("/1/action",version=1,action="start"),409)
        for link in ["http://example.org","https://user:pass@example.org",None]:
            self.assertEqual(self.post("/1/action",version=2,action="complete",notes="checked",evidence=link),422)
        self.assertEqual(self.post("/1/action",version=2,action="complete",
                                   notes="checked",evidence="https://example.org/check"),200)
        self.assertEqual(self.rows()[0]["status"],"completed")
        self.assertFalse(self.rows()[0]["overdue"])
        as_user(self)
        self.assertEqual(self.post("/1/action",version=3,action="cancel",notes="late"),409)

    def test_reassignment_and_cancel(self):
        self.post(**self.item)
        self.assertEqual(self.post("/1/schedule",officer="alex",due=self.item["due"],version=1),200)
        as_user(self,"sam","officer")
        self.assertEqual(self.rows(),[])
        as_user(self,"alex","officer")
        self.assertEqual(self.post("/1/action",version=2,action="cancel",notes="test"),403)
        as_user(self)
        self.assertEqual(self.post("/1/action",version=2,action="cancel",notes="test"),200)
        self.assertEqual(self.post(**self.item),201)

    def test_notification_deadlines_and_access(self):
        url=BASE+"/notifications"
        self.assertEqual(self.post(**(self.item|dict(due="2026-12-15"))),201)
        admin=self.client.get(url).json()
        self.assertEqual([r["kind"] for r in admin],["assigned"])
        keys=[admin[0]["key"]]
        self.assertEqual(self.post("/notifications/read",keys=keys),200)
        self.assertTrue(self.client.get(url).json()[0]["read"])
        as_user(self,"alex","officer")
        self.assertEqual(self.client.get(url).json(),[])
        self.assertEqual(self.post("/notifications/read",keys=keys),409)
        as_user(self,"sam","officer")
        self.assertFalse(self.client.get(url).json()[0]["read"])
        for d,kind in [(14,"tomorrow"),(15,"today"),(16,"overdue")]:
            self.clock.return_value=date(2026,12,d)
            alerts=self.client.get(url).json()
            self.assertEqual([r["kind"] for r in alerts],[kind,"assigned"])
            self.assertFalse(alerts[0]["read"])
            self.assertEqual(self.post("/notifications/read",keys=[alerts[0]["key"]]),200)
        self.assertEqual(self.post("/1/action",version=1,action="start"),200)
        self.assertEqual([r["kind"] for r in self.client.get(url).json()],["overdue"])
        self.assertEqual(self.post("/1/action",version=2,action="complete",notes="checked",
                                   evidence="https://example.org/check"),200)
        done=self.client.get(url).json()
        self.assertEqual([r["kind"] for r in done],["completed"])
        self.assertNotIn("evidence",done[0])
        self.assertNotIn("notes",done[0])
        as_user(self,"field","investigator")
        self.assertEqual(self.client.get(url).status_code,403)
        self.assertEqual(self.post("/notifications/read",keys=keys),403)

    def test_reassignment_retires_alerts(self):
        url=BASE+"/notifications"
        self.post(**self.item)
        old=self.client.get(url).json()
        self.post("/1/schedule",officer="alex",due=self.item["due"],version=1)
        self.assertEqual(self.post("/notifications/read",keys=[old[0]["key"]]),409)
        as_user(self,"sam","officer")
        self.assertEqual(self.client.get(url).json(),[])
        as_user(self)
        self.post("/1/action",version=2,action="cancel",notes="test")
        self.assertEqual(self.client.get(url).json(),[])
