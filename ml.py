"""Offline one-hour retrospective evaluation. No model is deployed or saved."""
import argparse
import csv
import json
import math
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

from pilot import WINDOWS

FEATURES = ["precip_1h_mm", "precip_3h_mm", "precip_6h_mm", "surface_m",
            "relative_m", "grade_pct", "channel_distance_m", "density_km_km2",
            "built_up_pct", "water_distance_m"]
FIELDS = ["segment_id", "snapshot", "observed_utc", "outcome", "source_url",
          "reviewer", "independent_verifier", "geometry_checked"]


def examples(db, stream):
    reader = csv.DictReader(stream)
    if reader.fieldnames != FIELDS:
        raise ValueError("Use the exact labels-template.csv header")
    seen, segments, records = set(), set(), []
    for line, row in enumerate(reader, 2):
        if None in row or not all(x and x.strip() for x in row.values()):
            raise ValueError(f"Missing evidence or extra fields at row {line}")
        source = urlsplit(row["source_url"])
        if (source.scheme != "https" or not source.hostname or
                row["reviewer"].strip().casefold() == row["independent_verifier"].strip().casefold()
                or row["geometry_checked"] != "yes" or row["outcome"] not in ("dry", "flooded")):
            raise ValueError(f"Invalid evidence metadata at row {line}")
        stamp = datetime.fromisoformat(row["observed_utc"].replace("Z", "+00:00"))
        if stamp.utcoffset() != timedelta(0) or stamp.minute or stamp.second or stamp.microsecond:
            raise ValueError(f"Expected an exact UTC hour at row {line}")
        key = row["segment_id"], stamp
        if key in seen:
            raise ValueError(f"Duplicate or conflicting observation at row {line}")
        seen.add(key)
        earlier = (stamp-timedelta(hours=1)).isoformat()
        match = db.execute("""SELECT h.* FROM street_hour h
            JOIN rainfall r ON r.area=h.area AND r.end_utc=?
            JOIN periods p ON p.storm=h.storm AND substr(r.end_ist,1,10)
                BETWEEN p.start_day AND p.end_day
            WHERE h.id=? AND h.snapshot=? AND h.end_utc=?""",
            (stamp.isoformat(), row["segment_id"], row["snapshot"], earlier)).fetchone()
        if not match:
            if not db.execute("SELECT 1 FROM streets WHERE id=? AND snapshot=?",
                              (row["segment_id"],row["snapshot"])).fetchone():
                raise ValueError(f"Missing segment or changed snapshot at row {line}")
            raise ValueError(f"Missing observation or prior rainfall hour in the same event at row {line}")
        segment = (match["osm_way"], match["lon"], match["lat"], stamp)
        if segment in segments:
            raise ValueError(f"Repeated segment across pilot windows at row {line}")
        segments.add(segment)
        values = [match[k] for k in FEATURES]
        if any(v is None or not math.isfinite(v) for v in values[:3]):
            raise ValueError(f"Incomplete prior rainfall at row {line}")
        if match["edge_window"] or match["channels_missing"]:
            for feature in ("channel_distance_m", "density_km_km2"):
                values[FEATURES.index(feature)] = None
        if stamp.year <= 2021:
            for feature in ("built_up_pct", "water_distance_m"):
                values[FEATURES.index(feature)] = None
        records.append(dict(id=row["segment_id"], area=match["area"], way=match["osm_way"], time=stamp.isoformat(),
                            event=match["storm"], x=values, y=int(row["outcome"] == "flooded")))
    return records


def partition(records, holdout_area=None):
    if not records:
        return [], []
    latest = max(records, key=lambda r: r["time"])["event"]
    test = [r for r in records if r["event"] == latest and
            (holdout_area is None or r["area"] == holdout_area)]
    if not test:
        raise ValueError("No observations for that area in the latest event")
    held = {r["way"] for r in test}
    if holdout_area:
        held.update(r["way"] for r in records if r["area"] == holdout_area)
    train = [r for r in records if r["event"] != latest and r["way"] not in held]
    return train, test


def split(records, holdout_area=None):
    if not records:
        raise ValueError("No reviewed street observations. Training blocked.")
    train, test = partition(records, holdout_area)
    if len({r["event"] for r in train}) < 2:
        raise ValueError("Need two earlier events after excluding held-out OSM ways")
    if max(r["time"] for r in train) >= min(r["time"] for r in test):
        raise ValueError("Overlapping evaluation periods")
    for group in (train, test):
        if {r["y"] for r in group} != {0, 1}:
            raise ValueError("Both explicit dry and flooded observations required in each split")
    return train, test


def fit_models(train):
    import numpy as np
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.impute import SimpleImputer
    from xgboost import XGBClassifier

    impute = SimpleImputer(strategy="median", keep_empty_features=True)
    x = impute.fit_transform(np.array([r["x"] for r in train], dtype=float))
    y = np.array([r["y"] for r in train])
    models = {"random_forest": RandomForestClassifier(n_estimators=80, random_state=42, n_jobs=1),
              "xgboost": XGBClassifier(n_estimators=80, max_depth=3, random_state=42, n_jobs=1)}
    for model in models.values():
        model.fit(x, y)
    return impute, models


def evaluate(train, test, synthetic=False):
    import numpy as np
    import shap
    from sklearn.metrics import average_precision_score, brier_score_loss, precision_score, recall_score
    from sklearn.metrics import auc, f1_score, precision_recall_curve, roc_auc_score

    impute, models = fit_models(train)
    xt = impute.transform(np.array([r["x"] for r in test], dtype=float))
    y, yt = [np.array([r["y"] for r in rows]) for rows in (train, test)]

    def metrics(prob):
        pred = prob >= .5
        precision, recall, _ = precision_recall_curve(yt, prob)
        bins = np.minimum((prob*5).astype(int), 4)
        calibration = []
        for i in range(5):
            mask = bins == i
            if mask.any():
                calibration.append(dict(count=int(mask.sum()), mean_score=float(prob[mask].mean()),
                                        observed_fraction=float(yt[mask].mean())))
        return dict(calibration=calibration, average_precision=average_precision_score(yt, prob),
                    f1=f1_score(yt, pred, zero_division=0), roc_auc=roc_auc_score(yt, prob),
                    pr_auc=auc(recall, precision), brier=brier_score_loss(yt, prob),
                    precision=precision_score(yt, pred, zero_division=0),
                    recall=recall_score(yt, pred, zero_division=0))

    report = dict(mode="SYNTHETIC TEST ONLY" if synthetic else "RETROSPECTIVE ONLY",
                  training_rows=len(train), test_rows=len(test), held_event=test[0]["event"],
                  training_prevalence_baseline=metrics(np.full(len(yt), y.mean())))
    for name, model in models.items():
        prob = model.predict_proba(xt)[:, 1]
        explanation = shap.TreeExplainer(model)(xt)
        values = explanation.values
        base = explanation.base_values
        if name == "random_forest":
            values, base = values[:, :, 1], base[:, 1]
            expected = prob
        else:
            expected = model.predict(xt, output_margin=True)
        np.testing.assert_allclose(base+values.sum(axis=1), expected, atol=1e-4)
        report[name] = dict(metrics=metrics(prob),
            shap_units="probability" if name == "random_forest" else "log odds",
            observations=[dict(segment=r["id"], observed_utc=r["time"], actual=r["y"],
                               score=float(prob[i]), base=float(base[i]),
                               missing=[k for k,v in zip(FEATURES,r["x"]) if v is None],
                               contributions=dict(zip(FEATURES, map(float, values[i]))))
                          for i, r in enumerate(test)])
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--labels", type=Path, default=Path("data/verified.csv"))
    parser.add_argument("--holdout-area", choices=tuple(WINDOWS))
    parser.add_argument("--evaluate", action="store_true")
    args = parser.parse_args()
    if not args.labels.is_file():
        parser.error("No reviewed labels supplied. Training blocked.")
    try:
        with closing(sqlite3.connect("file:data/features.sqlite?mode=ro", uri=True)) as db:
            db.row_factory = sqlite3.Row
            with args.labels.open(encoding="utf-8-sig", newline="") as stream:
                train, test = split(examples(db, stream), args.holdout_area)
    except (ValueError, sqlite3.Error) as exc:
        parser.error(str(exc))
    print("Training rows:", len(train), "held-out rows:", len(test))
    if args.evaluate:
        result = evaluate(train, test)
        result["holdout_area"] = args.holdout_area
        Path("data/evaluation.json").write_text(json.dumps(result, indent=2, allow_nan=False))
        print("Wrote data/evaluation.json")


if __name__ == "__main__":
    main()
