from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

import accounts
from api import app


class ScenarioHistory(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.enterContext(patch.object(accounts, "DB", Path(temp.name)/"accounts.sqlite"))
        self.client = self.enterContext(TestClient(app))
        self.user = dict(name="one", role="officer")
        app.dependency_overrides[accounts.current] = lambda: self.user
        self.addCleanup(app.dependency_overrides.pop, accounts.current, None)
        self.settings = dict(intensity=60, duration=60, capacity=.15, blockage=40, area=1, runoff=75)
        self.url = "/api/scenarios"

    def save(self, name=" Rain ", **changes):
        return self.client.post(self.url,json=dict(name=name,settings=self.settings|changes))

    def test_private_history(self):
        first = self.save().json()
        second = self.save(blockage=0).json()
        self.assertEqual(first["name"], "Rain")
        self.assertEqual(first["settings"], self.settings)
        self.assertEqual(self.client.get(self.url).json(), [second,first])
        url = self.url+"/"+str(first["id"])
        self.user.update(name="two", role="admin")
        self.assertEqual(self.client.get(self.url).json(), [])
        self.assertEqual(self.client.delete(url).status_code,404)
        self.user.update(name="one",role="officer")
        self.assertEqual(self.client.delete(url).status_code,200)
        self.assertEqual(self.client.get(self.url).json(), [second])

    def test_access_and_validation(self):
        for response in (self.save("  "), self.save("a"*65), self.save(area=21),
                         self.save(owner="two"), self.save(intensity=-1)):
            self.assertEqual(response.status_code,422)
        self.user.update(role="investigator")
        self.assertEqual(self.save().status_code,403)
        self.assertEqual(self.client.get(self.url).status_code,403)
        self.assertEqual(self.client.delete(self.url+"/1").status_code,403)

    def test_profile_isolation_and_validation(self):
        url = self.url+"/profiles"
        first = url+"/Velachery"
        profile = dict(area=2, capacity=.25, blockage=25, runoff=70)
        self.assertEqual(self.client.get(url).json(), {})
        self.assertEqual(self.client.put(first,json=profile).json(),profile)
        self.client.put(url+"/Madipakkam",json=profile)
        changed = dict(profile,blockage=0)
        self.client.put(first,json=changed)
        self.assertEqual(self.client.get(url).json(),{"Velachery":changed,"Madipakkam":profile})
        self.assertEqual(self.client.put(url+"/Other",json=profile).status_code,404)
        for bad in [dict(area=0),dict(blockage=110),dict(runoff=-1),dict(capacity=6),dict(owner="two"),dict(duration=60)]:
            self.assertEqual(self.client.put(first,json=profile|bad).status_code,422)
        self.user.update(name="two",role="admin")
        self.assertEqual(self.client.get(url).json(),{})
        self.user.update(role="investigator")
        self.assertEqual(self.client.get(url).status_code,403)
        self.assertEqual(self.client.put(first,json=profile).status_code,403)
