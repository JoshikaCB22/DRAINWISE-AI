# Drainwise AI demo audit · 17 December 2026

**Decision — demonstrate street screening and repair planning.** A one-hour street flood forecast still needs independent validation. There is no defensible Chennai accuracy percentage.

## What the data supports

The [pilot audit](audit_pilot.py) on the cached December extracts found 7,574 street segments and 336 hours over four storm windows. The 2,544,864 street-hours are input combinations. The three areas share one ERA5 grid in this snapshot. This limits local rainfall comparisons.

| Area | Segments | Screenable | Review first at 60 mm |
|---|---:|---:|---:|
| Velachery | 2,811 | 2,802 | 135 |
| Madipakkam | 2,303 | 2,300 | 68 |
| Pallikaranai | 2,460 | 64 | 0 |

The [street rule](ui/screen.mjs) flags eligible roads at least 2 m below nearby median terrain, more than 250 m from a mapped channel, with at least 50 mm accumulated rain. OpenStreetMap and Copernicus GLO-30 provide map and surface inputs. Mapped distance cannot establish underground drain capacity. Pallikaranai lacks channel coverage for 2,396 segments. Treat its zero flagged count as inconclusive.

The historical review queue has 26 reports from 13 sources and 108 candidate matches. The [separate hotspot archive](HOTSPOTS.md) has 40 points from 2015 and eight from 2020 inside the pilot areas. At 250 m, three later Velachery points share one earlier match. Proximity cannot prove repeated flooding on a particular street.

## What to show

1. Use Velachery. Compare minute 49 with minute 50 at 60 mm/h. Explain why the review count changes when the threshold is crossed.
2. In Simulation use one hectare, 75% runoff, 60 mm/h for one hour, 0.15 m³/s clear capacity and 40% blockage. Clearing completely leaves zero simulated excess.
3. In Optimization set ₹20,000 and 80%. The solver selects ₹5,000 cleaning, leaving 20% blockage. Excess drops from 126 to 18 m³, an 85.7% reduction. This is a modelled volume change, never a prediction accuracy score.
4. Download the printable report. Point out the difference between complete clearing and the priced cleaning option. The example assumes a hypothetical drain, immediate runoff and illustrative prices. Verify dimensions, downstream flow, blockage and contractor rates before making repair decisions.
5. Show Pallikaranai to explain incomplete coverage. Avoid safety or travel advice based on map colours.

## Work still needed

- **Before reporting accuracy** — the inspected observation database had zero rows and the pilot audit found no verified CSV. Collect independently reviewed flooded and dry street-hours with location, timing and source evidence. Missing reports cannot establish dry conditions. Follow [prediction readiness](PREDICTION_READINESS.md) and [evaluation code](ml.py) to hold out streets and storms, compare against a baseline and report precision, recall, PR-AUC and calibration. The [synthetic demo](ui/synthetic.json) tests the workflow only.
- **Before extending coverage** — prioritise a surveyed channel inventory for Pallikaranai. Verify connectivity, flow direction and outlets. Check actual repair outcomes against comparable storms.
- **Before presenting** — use the [walkthrough](DEMO.md) on the presentation laptop. Prepare the data in advance and keep a downloaded report available if online services fail.

## Verification scope

The local Git checkout had a corrupt object. Source files for these checks were retrieved from GitHub main. The run used existing local map and rainfall inputs. Docker, PostGIS, fresh upstream downloads and live weather were not verified.

- The production UI bundle built successfully. All 82 JavaScript tests and 111 Python tests passed with the optional dependencies installed, including the ML versions specified in [requirements-ml.txt](requirements-ml.txt).
- The synthetic playground regeneration check initially failed with a different package set including XGBoost CPU 3.4.1. Installing the repository's specified versions restored reproducibility. Run `python -m pip install -r requirements-ml.txt` before regenerating synthetic scores.
- The Python solver reproduced the ₹5,000 cleaning example above. The test counts establish software behaviour only.
- The first browser rehearsal timed out waiting for the map. The repeat run passed all 11 administrator views at widths of 1,280 and 390 pixels against local FastAPI, with a temporary database, simulated weather, external HTTPS requests blocked and local proxy bypass enabled. It checked scenario persistence, the GIS threshold, repair selection, municipal CSV and printable downloads, and the disabled export during a simulated weather outage. The cause of the initial timeout remains undetermined.
