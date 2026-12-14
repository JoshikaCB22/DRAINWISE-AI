"""Precompute a bounded fictional scenario grid with the replay's estimators."""
import json
from itertools import product
from pathlib import Path

from ml import fit_models, split
from synthetic_demo import examples


def generate():
    train, _ = split(examples())
    impute, models = fit_models(train)
    axes = [list(range(0, 66, 5)), list(range(-4, 5)), list(range(6))]
    # Hold the preceding five hours fixed at 20 mm then 25 mm.
    inputs = [[rain, rain+25, rain+45, 15, height, 2, 400, density, 65, 600]
              for rain, height, density in product(*axes)]
    x = impute.transform(inputs)
    scores = {k: [round(float(v), 6) for v in model.predict_proba(x)[:, 1]]
              for k, model in models.items()}
    return dict(mode="SYNTHETIC TEST ONLY", axes=axes, scores=scores)


if __name__ == "__main__":
    target = Path(__file__).with_name("ui")/"playground.json"
    target.write_text(json.dumps(generate(), allow_nan=False, separators=(",", ":"))+"\n")
