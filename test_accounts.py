import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from api import app
from accounts import create, Account, store


class Access(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for key,path in [('accounts.DB',self.root/'users.sqlite'),('observations.DATA',self.root)]:
            context = patch(key,path)
            context.start()
            self.addCleanup(context.stop)
        self.c = TestClient(app)
        self.addCleanup(self.c.close)
        self.password = "test-only-password"
        create(Account(name="admin",password=self.password,role="admin"))
        self.base = "/api/observations"

    def login(self,name):
        self.assertEqual(self.c.post("/api/login",json=dict(name=name,password=self.password)).status_code,200)

    def add(self,name,role):
        self.assertEqual(self.c.post("/api/admin/users",json=dict(name=name,role=role,password=self.password)).status_code,200)

    def test_sessions(self):
        self.assertEqual(self.c.get("/api/areas").status_code,401)
        self.login("admin")
        self.assertEqual(self.c.get("/api/areas").status_code,200)
        self.assertNotIn("digest",self.c.get("/api/admin").text)
        self.assertEqual(self.c.post("/api/logout",headers={"origin":"https://example.org"}).status_code,403)
        self.c.post("/api/logout")
        self.assertEqual(self.c.get("/api/me").status_code,401)

    def test_permissions(self):
        self.login("admin")
        self.add("field","investigator")
        self.add("staff","officer")
        cookie = self.c.cookies.get("drainwise_session")
        self.login("field")
        self.assertEqual(self.c.get("/api/admin").status_code,403)
        self.assertEqual(self.c.get(self.base+"/labels.csv").status_code,403)
        self.assertEqual(self.c.post("/api/optimize",json={}).status_code,403)
        with TestClient(app) as admin:
            admin.cookies.set("drainwise_session",cookie)
            self.assertEqual(admin.post("/api/admin/users/field?active=false").status_code,200)
        self.assertEqual(self.c.get("/api/me").status_code,401)
        self.login("staff")
        self.assertEqual(self.c.post(self.base,json={}).status_code,403)

    def test_observation_ownership(self):
        self.login("admin")
        self.add("field","investigator")
        self.add("officer","officer")
        f=dict(id="Velachery/1/0",properties=dict(snapshot="v1",kind="road"))
        (self.root/"Velachery.terrain.geojson").write_text(json.dumps(dict(features=[f])))
        item=dict(segment_id=f["id"],snapshot="v1",observed_utc="2021-01-01T00:00Z",
                  outcome="dry",source_url="https://example.org")
        self.c.post("/api/admin/intake?enabled=false")
        self.assertEqual(self.c.post(self.base,json=item).status_code,409)
        self.c.post("/api/admin/intake?enabled=true")
        self.assertEqual(self.c.post(self.base,json=item).status_code,201)
        path=self.base+"/1/review"
        decision=dict(action="approve",stage="pending",geometry_checked=True)
        self.assertEqual(self.c.post(path,json=decision).status_code,409)
        self.login("field")
        self.assertEqual(self.c.get(self.base).json(),[])
        self.assertEqual(self.c.post(path,json=decision).status_code,403)
        self.login("officer")
        self.assertEqual(self.c.post(path,json=decision|{"identity":"fake"}).status_code,422)
        self.assertEqual(self.c.post(path,json=decision).status_code,200)
        self.assertEqual(self.c.post(path,json=decision|{"stage":"reviewed"}).status_code,409)

    def test_legacy(self):
        self.login("admin")
        with sqlite3.connect(self.root/"observations.sqlite") as db:
            db.executescript("""CREATE TABLE observations(id INTEGER PRIMARY KEY,segment_id TEXT,
            snapshot TEXT,observed_utc TEXT, outcome TEXT, source_url TEXT,depth_cm REAL,
            photo BLOB,status TEXT,reviewer TEXT,independent_verifier TEXT);
            INSERT INTO observations(id,status,outcome) VALUES(1,'pending','dry');""")
        row=self.c.get(self.base).json()[0]
        self.assertIsNone(row["submitted_by"])
        self.assertEqual(row["outcome"],"dry")
        self.assertEqual(self.c.post(self.base+"/1/review",json=dict(
            action="approve",stage="pending",geometry_checked=True)).status_code,409)
