# Simulated ponding experiment

Can a Random Forest reproduce a simple water balance when given a complete one-hour storm? This offline experiment uses invented sites only. It has no measured Chennai outcomes, forecast lead time or connection to operational warnings.

## Reproduce

From the project root with Python 3.12, run

    python -m pip install -r requirements-ml.txt
    python -m unittest test_physics_experiment
    python physics_experiment.py

The script writes all 6,800 rows to `data/physics_experiment/synthetic.csv` and scores to `data/physics_experiment/metrics.json`. It trains in memory. The compact dataset here consists of [storms](storms.csv) and [sites](sites.csv). Pair every storm with every site **within its split**. Seed 42 gives 80 × 80 training cases and 20 × 20 held-out cases. No rainfall profile or site parameter vector repeats across splits. Cases within each split share inputs, so the 400 test cases do not represent 400 independent storms.

## Model

Each storm distributes 0–120 mm across four 15-minute intervals. An empty, flat-bottomed basin receives 10 cubic metres per millimetre per hectare multiplied by the runoff fraction. Each interval removes up to 900 seconds of unblocked flow capacity adjusted for blockage, limited by available water. The maximum stored volume divided by storage area gives peak water height. Subtract road elevation above the basin bed and clamp at zero. The illustrative target is peak road depth at least 10 cm. This threshold has no safety interpretation.

For example, 20 mm falling on one hectare with full runoff gives 200 m³. With 0.1 m³/s drainage and 1,000 m² of storage surface, an initial 15-minute burst leaves 110 m³, or 11 cm at bed level. Spread evenly over an hour, the same rain leaves no accumulated water at the interval endpoints.

The assumptions omit downstream constraints, changing storage geometry, travel time and subinterval peaks. The model sees the whole rain profile. It approximates this simulation and cannot establish advance warning performance.

## Results

Both forests use 120 trees, seed 42 and the default classification threshold. The full forest adds contributing area, runoff fraction, clear capacity, blockage, storage surface area and relative road elevation. No derived outputs, identifiers or split flags enter training.

| Model | Accuracy | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| Training majority | 63.0% | 0%* | 0% | 0% |
| Rain only | 65.5% | 54.2% | 43.9% | 48.5% |
| Rain and site | 83.5% | 84.7% | 67.6% | 75.2% |

*Zero by convention when no positives are predicted. The full forest missed 48 of 148 positive cases and flagged 18 of 252 negative cases. See [metrics](metrics.json) for confusion matrices ordered negative, positive. Prefer the direct calculation when these inputs are known. Independent street observations are still required for [Chennai evaluation](../../PREDICTION_READINESS.md).
