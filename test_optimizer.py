from auth_fixture import as_user
import unittest
from fastapi.testclient import TestClient
from api import app
from optimizer import Scenario, optimize


class Planning(unittest.TestCase):
    inputs = dict(intensity=60, duration=60, capacity=.15, blockage=40,
                  area=1, runoff=75, budget=20000, target=80)

    def plan(self, **changes):
        return optimize(Scenario(**(self.inputs | changes)))

    def test_default(self):
        p = self.plan()
        self.assertEqual([x["volume"] for x in p["options"][:3]], [126, 18, 0])
        self.assertEqual(p["options"][p["selected"]]["cost"], 5000)

    def test_comparison(self):
        options = self.plan()["options"]
        self.assertEqual([p["blockage"] for p in options], [40,20,4,40,20,4])
        self.assertEqual([p["available"] for p in options], [.09,.12,.144,.15,.2,.24])
        for p in options:
            self.assertAlmostEqual(p["volume"], max(0, .125-p["available"])*3600)
        zero = self.plan(intensity=0)["options"]
        self.assertTrue(all(p["volume"]==0 for p in zero))
        self.assertEqual(self.plan(capacity=5,blockage=0)["options"][-1]["available"],5.1)

    def test_no_action(self):
        for v in [dict(intensity=0),dict(target=0),dict(blockage=0)]:
            self.assertEqual(self.plan(**v)["selected"], 0)

    def test_budget(self):
        p = self.plan(target=100,budget=11999)
        self.assertIsNone(p["selected"])
        self.assertEqual(p["minimum"], 12000)
        self.assertEqual(self.plan(target=100,budget=12000)["selected"], 2)

    def test_combination(self):
        p = self.plan(intensity=96,target=100,budget=45000)
        self.assertEqual(p["selected"], 4)

    def test_unattainable(self):
        p = self.plan(intensity=300,target=100,budget=100000)
        self.assertIsNone(p["minimum"])
        self.assertIsNone(p["selected"])

    def test_validation(self):
        as_user(self)
        with TestClient(app) as client:
            for invalid in [dict(area=-1), dict(budget=-1), dict(target=101), dict(cost=10)]:
                self.assertEqual(client.post("/api/optimize",json=self.inputs | invalid).status_code,422)
