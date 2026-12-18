"""Discrete planning example for a single hypothetical drain."""
from decimal import Decimal as D
from ortools.sat.python import cp_model
from pydantic import BaseModel, ConfigDict, Field


class DrainProfile(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)
    capacity: float = Field(ge=0, le=5)
    blockage: int = Field(ge=0, le=100)
    area: float = Field(ge=.1, le=20)
    runoff: int = Field(ge=0, le=100)


class DrainSettings(DrainProfile):
    intensity: int = Field(ge=0, le=300)
    duration: int = Field(ge=5, le=360)


class Scenario(DrainSettings):
    budget: int = Field(ge=0, le=10000000)
    target: int = Field(ge=0, le=100)


def interventions(s):
    """Shared illustrative prices and effects for both water balance models."""
    for upgrade in (False, True):
        for name, cost, remaining in [("", 0, "1"), ("Cleaning", 5000, ".5"),
                                      ("Desilting", 12000, ".1")]:
            nominal = D(str(s.capacity)) + (D(".10") if upgrade else 0)
            actions = [name] if name else []
            if upgrade:
                actions.append("Capacity upgrade")
            yield (" + ".join(actions) or "No intervention", cost+40000*upgrade,
                   nominal, D(remaining)*s.blockage)


def optimize(s):
    # Compare volumes in sixths of a cubic metre to avoid dividing by 360.
    incoming = D(str(s.area))*s.intensity*s.runoff*s.duration/100
    options = []
    for name, cost, nominal, blockage in interventions(s):
        available = nominal*(1-blockage/100)
        excess = max(D(0), incoming-available*s.duration*360)
        if not options:
            baseline = excess
        options.append(dict(name=name, cost=cost, volume=float(excess/6),
                            blockage=float(blockage), available=float(available),
                            meets=excess*100 <= baseline*(100-s.target)))

    model = cp_model.CpModel()
    choices = [model.new_bool_var(p["name"]) for p in options]
    model.add_exactly_one(choices)
    total = sum(x*p["cost"] for x, p in zip(choices, options))
    model.add(total <= s.budget)
    for x, p in zip(choices, options):
        if not p["meets"]:
            model.add(x == 0)
    model.minimize(total)
    solver = cp_model.CpSolver()
    solver.parameters.num_search_workers = 1
    status = solver.solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.INFEASIBLE):
        raise RuntimeError("No proven optimization result")
    selected = next((i for i, x in enumerate(choices) if solver.value(x)), None) if status == cp_model.OPTIMAL else None
    return dict(options=options, selected=selected,
                minimum=min((p["cost"] for p in options if p["meets"]), default=None))
