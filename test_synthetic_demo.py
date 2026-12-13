import json
import unittest
from importlib.util import find_spec
from pathlib import Path

from ml import FEATURES, split
from synthetic_demo import examples, generate


class SyntheticDemo(unittest.TestCase):
    def test_separation_and_replay(self):
        train, test = split(examples())
        self.assertEqual((len(train), len(test)), (320, 48))
        self.assertFalse({r["way"] for r in train} & {r["way"] for r in test})
        self.assertEqual({r["area"] for r in train+test}, {"Fictional"})
        data = json.loads(Path(__file__).with_name("ui").joinpath("synthetic.json").read_text())
        self.assertEqual(data["mode"], "SYNTHETIC TEST ONLY")
        self.assertEqual(data["features"], FEATURES)
        for case, row in zip(data["cases"], test, strict=True):
            self.assertEqual((case["name"],case["inputs"],case["actual"]),
                             (row["id"],row["x"],row["y"]))
            for model in ("random_forest","xgboost"):
                self.assertIn(case[model]["driver"], FEATURES)
                self.assertTrue(0 <= case[model]["score"] <= 1)

    @unittest.skipUnless(all(find_spec(m) for m in ("shap","xgboost","sklearn")), "Optional ML stack")
    def test_runs_in_memory(self):
        result = generate()
        self.assertEqual(result["training"], 320)
        self.assertEqual(len(result["cases"]), 48)
        self.assertEqual(set(result["metrics"]), {"baseline","random_forest","xgboost"})
