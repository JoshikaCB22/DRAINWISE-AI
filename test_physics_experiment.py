import unittest
from importlib.util import find_spec
from physics_experiment import FEATURES, RAIN, SITE, generate, simulate, evaluate


class Experiment(unittest.TestCase):
    def test_volume_conservation(self):
        for blockage in (0, 50, 100):
            result = simulate([5, 0, 20, 4], 2, .8, .15, blockage, 800, 3)
            self.assertAlmostEqual(result["drained_m3"] + result["end_m3"], 29*20*.8)

    def test_road_threshold(self):
        for elevation, expected in [(0, 1), (1, 0)]:
            result = simulate([10, 0, 0, 0], 1, 1, .1, 100, 1000, elevation)
            self.assertEqual(result["simulated_ponding"], expected)

    def test_timing(self):
        steady = simulate([5]*4, 1, 1, .1, 0, 1000, 0)
        burst = simulate([20, 0, 0, 0], 1, 1, .1, 0, 1000, 0)
        self.assertEqual(steady["peak_cm"], 0)
        self.assertEqual(burst["peak_cm"], 11)
        self.assertEqual(burst["end_m3"], 0)

    def test_design(self):
        rows = list(generate())
        self.assertEqual(len(rows), 6800)
        self.assertEqual(rows, list(generate()))
        self.assertEqual(set(FEATURES), set(RAIN + SITE))
        self.assertFalse(set(FEATURES) & {"peak_cm", "simulated_ponding", "end_m3", "drained_m3"})
        for keys in [RAIN, SITE, ["storm"], ["site"]]:
            train, test = [{tuple(r[k] for k in keys) for r in rows if r["split"] == group}
                           for group in ["train", "test"]]
            self.assertFalse(train & test)
            self.assertEqual((len(train), len(test)), (80, 20))

    @unittest.skipUnless(find_spec("sklearn"), "optional ML stack")
    def test_shared_site_rejected(self):
        rows = list(generate())
        rows[-1]["site"] = rows[0]["site"]
        with self.assertRaisesRegex(ValueError, "Shared site"):
            evaluate(rows)

    def test_grouped_shuffle(self):
        from random import Random
        from physics_experiment import shuffled_matrix
        rows = [r for r in generate() if r["split"] == "test"]
        for keys, group in [(RAIN, "storm"), (["capacity_m3s"], "site")]:
            changed = shuffled_matrix(rows, keys, group, Random(42))
            donors = {}
            for row, values in zip(rows, changed):
                record = dict(zip(FEATURES, values))
                profile = tuple(record[k] for k in keys)
                self.assertEqual(donors.setdefault(row[group], profile), profile)
                for k in set(FEATURES) - set(keys):
                    self.assertEqual(record[k], row[k])
            original = {r[group]: tuple(r[k] for k in keys) for r in rows}
            self.assertCountEqual(donors.values(), original.values())
            self.assertNotEqual(donors, original)

    @unittest.skipUnless(find_spec("sklearn") and find_spec("xgboost"), "optional ML stack")
    def test_comparison(self):
        report = evaluate(list(generate()))
        for name in ("full", "xgboost"):
            result = report[name]
            self.assertEqual(sum(map(sum, result["confusion"])), report["test"])
            self.assertEqual(sum(result["confusion"][1]), report["test_positive"])
            self.assertEqual(set(result["permutation_f1"]), {"rain_profile", *SITE})
