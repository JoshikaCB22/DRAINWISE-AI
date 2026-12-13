import io
import json
import sqlite3
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient
from api import app
from auth_fixture import as_user
import event_store
from features import SCHEMA


def response(value=1):
    times = [(datetime(2023,12,7)+timedelta(hours=i)).strftime("%Y-%m-%dT%H:%M")
             for i in range(48)]
    return io.BytesIO(json.dumps([dict(latitude=x,longitude=y,utc_offset_seconds=0,
        hourly_units=dict(precipitation="mm"),hourly=dict(time=times,precipitation=[value]*48))
        for x,y in event_store.POINTS.values()]).encode())


class Imports(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        override = patch.object(event_store,"DATA",self.root)
        override.start()
        self.addCleanup(override.stop)
        self.db = sqlite3.connect(self.root/"features.sqlite")
        self.addCleanup(self.db.close)
        self.db.executescript(SCHEMA+"INSERT INTO periods VALUES ('old','2023-12-03','2023-12-07');")
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        self.item = dict(storm="rain-test",start="2023-12-08",end="2023-12-08")
        as_user(self)

    def post(self,**changes):
        return self.client.post("/api/admin/events",json=self.item | changes)

    def test_import_replay_and_overlap(self):
        with patch.object(event_store,"urlopen",return_value=response()) as fetch:
            self.assertEqual(self.post().status_code,201)
            self.assertEqual(self.post(storm="different").status_code,422)
            self.assertEqual(self.post(start="2023-12-09",end="2023-12-09").status_code,422)
            fetch.assert_called_once()
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.executescript(SCHEMA)
        event_store.replay(db,self.root)
        query = "SELECT * FROM rainfall ORDER BY area,end_utc"
        self.assertEqual(db.execute(query).fetchall(),self.db.execute(query).fetchall())
        self.assertEqual(db.execute("SELECT count(*) FROM rainfall").fetchone()[0],72)
        self.assertEqual(event_store.extra_rain("Velachery",{}),[])

    def test_incomplete_rollback(self):
        with patch.object(event_store,"urlopen",return_value=response(None)):
            self.assertEqual(self.post().status_code,422)
        self.assertEqual(event_store.read_archive(self.root),[])
        self.assertEqual(self.db.execute("SELECT storm FROM periods").fetchall(),[("old",)])

    def test_permissions_and_dates(self):
        with patch.object(event_store,"urlopen") as fetch:
            self.assertEqual(self.post(end="2024-02-01").status_code,422)
            self.assertEqual(self.post(storm="../abc").status_code,422)
            as_user(self,"joe","officer")
            self.assertEqual(self.post().status_code,403)
            fetch.assert_not_called()
