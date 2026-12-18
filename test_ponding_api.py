import json
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from api import app
from auth_fixture import as_user
from ponding_api import models


class PondingAPI(unittest.TestCase):
    inputs = dict(rain=[19, 4, 16, 12], area=1.3, capacity=.17, runoff=76,
                  blockage=55, storage=1280, elevation=8)
    client = TestClient(app)

    def post(self, **updates):
        return self.client.post("/api/ponding", json=self.inputs | updates)

    def test_access(self):
        as_user(self, role="investigator")
        self.assertEqual(self.post().status_code, 403)

    def test_invalid(self):
        as_user(self)
        for bad in [dict(rain=[31]*4), dict(rain=[0]), dict(rain=[-1,1,2,3]),
                    dict(storage=0), dict(blockage=91), dict(runoff=True), dict(other=2)]:
            self.assertEqual(self.post(**bad).status_code, 422)

    def test_custom(self):
        as_user(self)
        result = self.post().json()
        self.assertEqual(result["mode"], "SIMULATION_ONLY")
        self.assertEqual(result["total"], 51)
        self.assertGreaterEqual(result["depth"], result["clearDepth"])
        zero = self.post(blockage=0).json()
        self.assertEqual(result["clearDepth"], zero["depth"])
        self.assertEqual([m["cleared"] for m in result["models"]], [m["score"] for m in zero["models"]])
        self.assertGreater(models.cache_info().hits, 0)

    def test_saved_scores(self):
        as_user(self)
        data = json.loads(Path(__file__).with_name("ui").joinpath("ponding.json").read_text())
        for index in [0, 12, 87, 399]:
            storm, site = divmod(index, len(data["sites"]))
            area, runoff, capacity, blockage, storage, elevation = data["sites"][site]
            result = self.post(rain=data["storms"][storm], area=area, runoff=round(runoff*100),
                               capacity=capacity, blockage=blockage, storage=storage, elevation=elevation).json()
            for model in result["models"]:
                score, clear, label = data[model["key"]][index]
                self.assertEqual((score/100, clear/100, label),
                                 (model["score"], model["cleared"], model["prediction"]))

    def test_repair_depths(self):
        as_user(self)
        data = self.post(rain=[20,0,0,0], area=1, runoff=90, capacity=.2,
                         blockage=80, storage=1000, elevation=0).json()
        options = data["repairs"]
        self.assertEqual([p["cost"] for p in options], [0,5000,12000,40000,45000,52000])
        self.assertAlmostEqual(options[0]["depth"], data["depth"])
        self.assertEqual([p["depth"] for p in options], [14.4,7.2,1.44,12.6,1.8,0])
        self.assertEqual([p["blockage"] for p in options], [80,40,8,80,40,8])
        self.assertEqual([p["capacity"] for p in options], [.2,.2,.2,.3,.3,.3])
