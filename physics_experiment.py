"""Isolated synthetic ponding experiment. Never writes to the observation store."""
import csv
import json
from pathlib import Path
from random import Random

RAIN = [f"rain_{i}_mm" for i in range(1, 5)]
SITE = ["area_ha", "runoff_fraction", "capacity_m3s", "blockage_pct",
        "storage_area_m2", "road_above_bed_cm"]
FEATURES = RAIN + SITE
THRESHOLD_CM = 10


def simulate(rain, area_ha, runoff_fraction, capacity_m3s, blockage_pct,
             storage_area_m2, road_above_bed_cm):
    """Return peak road depth and water balance for an initially empty basin."""
    if (len(rain) != 4 or min(rain) < 0 or area_ha <= 0 or not 0 <= runoff_fraction <= 1
            or capacity_m3s < 0 or not 0 <= blockage_pct <= 100
            or storage_area_m2 <= 0 or road_above_bed_cm < 0):
        raise ValueError("Invalid catchment or storm")
    limit = capacity_m3s * (1 - blockage_pct / 100) * 900
    stored = drained = peak = 0.
    for mm in rain:
        stored += mm * area_ha * 10 * runoff_fraction
        out = min(limit, stored)
        stored -= out
        drained += out
        peak = max(peak, stored)
    depth = max(0., 100 * peak / storage_area_m2 - road_above_bed_cm)
    return dict(peak_cm=depth, end_m3=stored, drained_m3=drained,
                simulated_ponding=int(depth >= THRESHOLD_CM))


def generate(seed=42):
    rng = Random(seed)
    for split, size in (("train", 80), ("test", 20)):
        sites = [(rng.randint(5, 30)/10, rng.randint(35, 95)/100,
                  rng.randint(5, 40)/100, rng.randint(0, 90),
                  rng.randint(500, 2500), rng.randint(0, 30)) for _ in range(size)]
        for storm in range(size):
            total = rng.randint(0, 120)
            cuts = sorted([0, total] + [rng.randint(0, total) for _ in range(3)])
            rain = [b-a for a, b in zip(cuts, cuts[1:])]
            for site, settings in enumerate(sites):
                yield dict(mode="SIMULATION_ONLY", split=split, site=f"{split}-site-{site}",
                           storm=f"{split}-storm-{storm}", **dict(zip(RAIN, rain)),
                           **dict(zip(SITE, settings)), **simulate(rain, *settings))


def shuffled_matrix(rows, keys, group, rng):
    """Move whole storm profiles or one site property consistently across repeats."""
    donors = {r[group]: r for r in rows}
    order = list(donors.values())
    rng.shuffle(order)
    mapping = dict(zip(donors, order))
    return [[(mapping[r[group]] if k in keys else r)[k] for k in FEATURES] for r in rows]


def importance(model, test, truth, baseline, repeats=20):
    from statistics import mean, pstdev
    from sklearn.metrics import f1_score

    results = {}
    for name in ["rain_profile", *SITE]:
        rng = Random(42)
        keys, group = (RAIN, "storm") if name == "rain_profile" else ([name], "site")
        batch = [row for _ in range(repeats) for row in shuffled_matrix(test, keys, group, rng)]
        predictions = model.predict(batch).reshape(repeats, len(test))
        drops = [baseline - f1_score(truth, p, zero_division=0) for p in predictions]
        results[name] = dict(mean_drop=mean(drops), sd=pstdev(drops))
    return results


def train_classifier(matrix, labels, boosted):
    from sklearn.ensemble import RandomForestClassifier
    from xgboost import XGBClassifier

    options = dict(n_estimators=120, random_state=42, n_jobs=1)
    model = (XGBClassifier(max_depth=3, learning_rate=.1, **options)
             if boosted else RandomForestClassifier(**options))
    return model.fit(matrix, labels)


def evaluate(rows, dashboard=None):
    import sklearn
    from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score

    train, test = ([r for r in rows if r["split"] == group] for group in ("train", "test"))
    for key in ("site", "storm"):
        if {r[key] for r in train} & {r[key] for r in test}:
            raise ValueError("Shared " + key)
    y = [r["simulated_ponding"] for r in train]
    truth = [r["simulated_ponding"] for r in test]
    if len(set(y)) < 2 or len(set(truth)) < 2:
        raise ValueError("Both outcomes required in each split")

    def score(pred):
        return dict(accuracy=accuracy_score(truth, pred), precision=precision_score(truth, pred, zero_division=0),
                    recall=recall_score(truth, pred, zero_division=0), f1=f1_score(truth, pred, zero_division=0),
                    confusion=confusion_matrix(truth, pred, labels=[0, 1]).tolist())

    import xgboost

    def fit(keys, boosted=False):
        def matrix(group):
            return [[r[k] for k in keys] for r in group]
        model = train_classifier(matrix(train), y, boosted)
        result = score(model.predict(matrix(test)))
        if keys == FEATURES:
            if dashboard is not None:
                clear = [dict(row, blockage_pct=0) for row in test]
                scores = model.predict_proba(matrix(test + clear))[:, 1]
                dashboard["boost" if boosted else "forest"] = [
                    [round(float(scores[i])*10000), round(float(scores[i+len(test)])*10000), int(label)]
                    for i, label in enumerate(model.predict(matrix(test)))]
            result["permutation_f1"] = importance(model, test, truth, result["f1"])
        return result

    return dict(mode="SIMULATION_ONLY", sklearn=sklearn.__version__, threshold_cm=THRESHOLD_CM,
                train=len(train), test=len(test), test_positive=sum(truth),
                majority=score([int(sum(y)*2 > len(y))]*len(test)),
                rainfall_only=fit(RAIN), full=fit(FEATURES),
                xgboost_version=xgboost.__version__, xgboost=fit(FEATURES, boosted=True))


if __name__ == "__main__":
    folder = Path("data/physics_experiment")
    folder.mkdir(parents=True, exist_ok=True)
    rows = list(generate())
    with (folder / "synthetic.csv").open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    dashboard = dict(mode="SIMULATION_ONLY", threshold=THRESHOLD_CM)
    metrics = evaluate(rows, dashboard)
    test = [r for r in rows if r["split"] == "test"]
    def profiles(group, keys):
        return list({r[group]: [r[k] for k in keys] for r in test}.values())
    dashboard["storms"] = profiles("storm", RAIN)
    dashboard["sites"] = profiles("site", SITE)
    assert [list(r[k] for k in FEATURES) for r in test] == [
        rain + site for rain in dashboard["storms"] for site in dashboard["sites"]]
    for name, key in [("forest", "full"), ("boost", "xgboost")]:
        drops = metrics[key]["permutation_f1"]
        dashboard[name+"Drops"] = [round(100*drops[k]["mean_drop"], 2)
                                    for k in ["rain_profile", *SITE]]
    (folder / "ponding.json").write_text(json.dumps(dashboard, separators=(",", ":"))+"\n")
    report = json.dumps(metrics, indent=2)
    (folder / "metrics.json").write_text(report + "\n", encoding="utf-8")
    print(report)
