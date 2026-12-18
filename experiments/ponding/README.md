# Simulated ponding experiment

Can Random Forest and XGBoost reproduce a simple water balance when given a complete one-hour storm? This offline experiment uses invented sites only. It has no measured Chennai outcomes, forecast lead time or connection to operational warnings.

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

Both Random Forest variants and XGBoost use 120 trees, seed 42 and default classification thresholds. XGBoost uses depth 3 and learning rate 0.1. The full forest adds contributing area, runoff fraction, clear capacity, blockage, storage surface area and relative road elevation. No derived outputs, identifiers or split flags enter training.

| Model | Accuracy | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| Training majority | 63.0% | 0%* | 0% | 0% |
| Random Forest, rain only | 65.5% | 54.2% | 43.9% | 48.5% |
| Random Forest, rain and site | 83.5% | 84.7% | 67.6% | 75.2% |
| XGBoost, rain and site | 85.5% | 89.5% | 68.9% | 77.9% |

*Zero by convention when no positives are predicted. The full forest missed 48 of 148 positive cases and flagged 18 of 252 negative cases. See [metrics](metrics.json) for confusion matrices ordered negative, positive. Prefer the direct calculation when these inputs are known. Independent street observations are still required for [Chennai evaluation](../../PREDICTION_READINESS.md).

XGBoost caught 102 of 148 positive cases and made 12 false alarms. Its two percentage point accuracy gain came from six fewer false alarms and two fewer missed cases. Both models missed around a third of the simulated positives. This comparison covers one fixed split only.

## Which inputs mattered?

The table shows the mean loss in F1 points after shuffling one input on the held-out set, with no retraining. Each model received the same 20 seeded permutations. Each four-interval rainfall profile moved together across storms. Each site property moved across sites, retaining the same replacement for all storms at that site.

| Input | Random Forest | XGBoost |
|---|---:|---:|
| Four-interval rainfall profile | 21.92 | 21.95 |
| Contributing area | 16.89 | 17.41 |
| Runoff fraction | 5.32 | 7.55 |
| Blockage | 3.62 | 4.78 |
| Storage surface area | 3.77 | 3.48 |
| Clear drain capacity | 1.99 | 2.12 |
| Road elevation above basin bed | 1.99 | 0.66 |

These values measure how much each fitted model relies on an input within this simulation. Rain is a group of four variables. The values cannot establish physical causes, identify the best repair or be added as percentages of flood risk. The JSON stores mean drops and standard deviations as fractions. Variation across shuffles does not measure uncertainty across cities or datasets.

## Dashboard replay

Open Simulation and scroll to the ponding comparison. Select a storm and a site or jump to the next disagreement. The 400 combinations are fixed test cases. Each card compares its original score with a second model run in which only blockage changes to 0%. This sensitivity check cannot establish actual repair effectiveness.

The experiment also generates `data/physics_experiment/ponding.json`. To refresh the offline panel, copy that file to `ui/ponding.json` and the corresponding metrics to `experiments/ponding/metrics.json`. Run `node --test ui/ponding.test.mjs` and rebuild the frontend. Each model row stores the original score and zero-blockage score in basis points, then the original class from predict. Rows use storm-major, site-minor order. Scores are rounded only for storage. The dashboard independently computes peak depths from the input profiles.

## Custom inputs

Install the updated runtime with `python -m pip install -r requirements.txt` and rebuild the UI with `npm run build`. Restart the server. Docker users can rebuild via `docker compose up --build`.

In Simulation, select a saved storm and site, then choose **Try custom inputs**. Edit the four quarter-hour rain amounts (up to 120 mm combined), contributing area, runoff, capacity, blockage, storage area and road elevation. Choose **Run both models**. Editing clears the previous predictions. Reset restores the selected case.

The staff-only POST endpoint `/api/ponding` fits the two classifiers on the 6,400 deterministic training cases once per server process, on first use. It holds them in memory and scores both the custom inputs and the same inputs with 0% blockage. The peak depth comes from the separate water balance. The saved replay and importance chart continue to use the original 400 test cases. Custom inputs do not change the training data, test metrics or map. The models may be unreliable for unusual combinations even within the allowed ranges. This experiment uses a complete fictional storm and cannot provide a Chennai forecast.

## Peak depth repair planner

After running both models, adjust the repair budget and peak depth reduction percentage. The planner simulates all six interventions using the same quarter-hour water balance and unchanged rainfall. It ranks by the lowest price meeting the depth target. If none fits the budget, it selects the lowest affordable peak, preferring lower cost on ties. The panel distinguishes a funding shortfall from an unreachable target. Zero initial depth requires no spending.

For example, enter 20, 0, 0 and 0 mm with 1 ha, 90% runoff, 0.20 m³/s capacity, 80% blockage, 1,000 m² storage and 0 cm road elevation. At an 80% reduction target, the 14.4 cm peak must fall to 2.88 cm or less. Desilting at ₹12,000 leaves 1.44 cm. With ₹6,000 available, cleaning at ₹5,000 leaves 7.2 cm and misses the target. The funding gap for desilting is ₹6,000.

These are illustrative prices and simulated depths. The separate Optimization page targets excess volume under steady rainfall. Its results can differ.

## Storm replay

Run a custom case and scroll to Storm replay. Press Play storm for an 18-second comparison or jump to any minute without playing. Follow planner updates the right side when budget or target changes. Selecting a specific option previews it without changing the recommendation. For the example above, jump to minute 15 to compare 14.40 cm before intervention with 1.44 cm after desilting.

Both scenes start empty and share a vertical depth scale. The replay treats each quarter-hour rainfall rate as constant and limits outflow to the available water and effective drain capacity. The readout shows road depth and cumulative drained volume. Some stored water can remain below the road. The pipe and rain graphics are schematic. The replay stops at minute 60 even if water remains.
