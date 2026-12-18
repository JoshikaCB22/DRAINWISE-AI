"""On-demand inference for fictional scenarios only."""
from functools import lru_cache
from threading import Lock
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, model_validator

from optimizer import interventions
from physics_experiment import FEATURES, THRESHOLD_CM, generate, simulate, train_classifier


class PondingInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)
    rain: list[Annotated[int, Field(ge=0, le=120)]] = Field(min_length=4, max_length=4)
    area: float = Field(ge=.5, le=3)
    runoff: int = Field(ge=35, le=95)
    capacity: float = Field(ge=.05, le=.4)
    blockage: int = Field(ge=0, le=90)
    storage: int = Field(ge=500, le=2500)
    elevation: int = Field(ge=0, le=30)

    @model_validator(mode="after")
    def check_total(self):
        if sum(self.rain) > 120:
            raise ValueError("Total rain must be at most 120 mm")
        return self


_training = Lock()


@lru_cache(maxsize=1)
def models():
    rows = [r for r in generate() if r["split"] == "train"]
    matrix = [[r[k] for k in FEATURES] for r in rows]
    labels = [r["simulated_ponding"] for r in rows]
    return [train_classifier(matrix, labels, boosted) for boosted in (False, True)]


def repair_depths(s: PondingInput):
    options = []
    for name, cost, capacity, blockage in interventions(s):
        run = simulate(s.rain, s.area, s.runoff / 100, float(capacity),
                       float(blockage), s.storage, s.elevation)
        options.append(dict(name=name, cost=cost, capacity=float(capacity), blockage=float(blockage), depth=round(run["peak_cm"], 9)))
    return options


def predict(s: PondingInput):
    sites = [[s.area, s.runoff / 100, s.capacity, b, s.storage, s.elevation]
             for b in (s.blockage, 0)]
    before, clear = [simulate(s.rain, *site) for site in sites]
    inputs = [s.rain + site for site in sites]
    with _training:
        fitted = models()
    results = []
    for key, model in zip(("forest", "boost"), fitted):
        score, cleared = model.predict_proba(inputs)[:, 1]
        prediction = int(model.predict(inputs)[0])
        results.append(dict(key=key, score=round(float(score)*10000)/100,
                            cleared=round(float(cleared)*10000)/100, prediction=prediction,
                            correct=prediction == before["simulated_ponding"]))
    return dict(mode="SIMULATION_ONLY", threshold=THRESHOLD_CM, models=results, repairs=repair_depths(s),
                depth=before["peak_cm"], clearDepth=clear["peak_cm"], total=sum(s.rain))
