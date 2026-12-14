import json
import unittest
from importlib.util import find_spec
from pathlib import Path

from playground import generate


class Playground(unittest.TestCase):
    def test_grid(self):
        data = json.loads(Path(__file__).with_name("ui").joinpath("playground.json").read_text())
        self.assertEqual(data["mode"], "SYNTHETIC TEST ONLY")
        self.assertEqual(list(map(len, data["axes"])), [14, 9, 6])
        self.assertEqual(set(data["scores"]), {"random_forest", "xgboost"})
        for scores in data["scores"].values():
            self.assertEqual(len(scores), 756)
            self.assertTrue(all(0 <= v <= 1 for v in scores))
            for stride, size in ((54,14), (6,9), (1,6)):
                self.assertTrue(any(scores[i] != scores[i+stride] for i in range(756)
                                    if (i//stride) % size < size-1))

    @unittest.skipUnless(find_spec("sklearn") and find_spec("xgboost"), "Optional ML stack")
    def test_regeneration(self):
        data = generate()
        saved = json.loads(Path(__file__).with_name("ui").joinpath("playground.json").read_text())
        self.assertEqual(data["axes"], saved["axes"])
        for key, scores in data["scores"].items():
            for a,b in zip(scores, saved["scores"][key], strict=True):
                self.assertAlmostEqual(a,b,places=5)
