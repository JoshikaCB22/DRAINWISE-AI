"""Generate an isolated dashboard replay using only fictional street-hours."""
import json
from pathlib import Path
from random import Random

from ml import FEATURES, evaluate, split


def examples():
    rng = Random(42)
    rows = []
    for event, size in enumerate((160, 160, 48), start=1):
        for i in range(size):
            rain = rng.randint(0, 65)
            three = rain + rng.randint(0, 65)
            six = three + rng.randint(0, 60)
            relative = rng.randint(-40, 40)/10
            built = rng.randint(10, 100)
            density = rng.randint(0, 50)/10
            # Invented, noisy teaching rule. No hydrological calibration.
            signal = rain + .35*three - 7*relative + .25*built - 4*density
            flooded = signal + rng.gauss(0, 14) > 60
            features = [rain, three, six, rng.randint(5, 25), relative,
                        rng.randint(0, 50)/10, rng.randint(0, 800), density,
                        built, rng.randint(0, 1200)]
            if i % 9 == 0:
                features[6:8] = [None, None]
            way = event*1000+i
            rows.append(dict(id=f"Demo {event}-{i+1:02}", area="Fictional", way=way,
                             time=f"200{event}-01-01T00:00:00+00:00",
                             event=f"Storm {event}", x=features, y=int(flooded)))
    return rows


def generate():
    train, test = split(examples())
    report = evaluate(train, test, synthetic=True)
    models = ("random_forest", "xgboost")
    metrics = {"baseline": report["training_prevalence_baseline"],
               **{m: report[m]["metrics"] for m in models}}
    cases = []
    for i, row in enumerate(test):
        case = dict(name=row["id"], inputs=row["x"], actual=row["y"])
        for model in models:
            obs = report[model]["observations"][i]
            key, value = max(obs["contributions"].items(), key=lambda kv: abs(kv[1]))
            case[model] = dict(score=round(obs["score"], 6), driver=key, effect=round(value, 5))
        cases.append(case)
    return dict(mode=report["mode"], training=len(train), features=FEATURES,
                metrics={name: {k: round(float(m[k]), 4) for k in ("precision","recall","f1")}
                         for name, m in metrics.items()}, cases=cases)


if __name__ == "__main__":
    target = Path(__file__).with_name("ui")/"synthetic.json"
    target.write_text(json.dumps(generate(), allow_nan=False, separators=(",", ":"))+"\n")
    print("Synthetic dashboard replay written to", target)
