# Drainwise AI · Final-year demonstration

**A five-minute walkthrough for a local Chennai pilot**

> Imagine you have ₹20,000 and three neighbourhoods to inspect before rain. Which streets deserve a closer look, what would clearing a drain change, and what evidence would you need before approving a repair?

Drainwise combines street maps, rainfall, terrain and drainage connections to help answer those questions. It screens streets for inspection and compares hypothetical repairs. It cannot tell residents whether a street will flood.

## One-minute guided demo

From the landing page, choose **Start demo** without signing in. The public walkthrough begins with the December 2026 Velachery audit snapshot at 60 mm of rain and switches to a fictional 90 mm storm. It makes no requests for protected road or account data. **Open dashboard** focuses the sign-in form. On first launch, **Set up workspace** focuses the setup code instead.

Sign in as an administrator or officer, select the pilot area and use **Overview → Start guided demo**. The first step counts actual mapped segments under a hypothetical 90 mm storm. If the layer is missing, it reports the gap and continues. The other three steps share fictional storm 20 and site 17 from the saved ponding experiment. They compare both model scores, animate the same water balance and check six interventions for an 80% peak reduction within ₹20,000.

Use Pause, Resume, Back, Next or the step headings to control the tour. Dragging the storm slider pauses playback. The last screen stays open for questions. Replay restarts the clock. Escape or Exit demo returns to Overview without writing any data. Reduced-motion users start paused. Switching browser tabs also pauses the clock.

## Before presenting

1. Follow the [native setup](README.md#start-without-docker) on the presentation laptop well before the session. Initial downloads need internet. Keep the prepared data folder and sign in locally as an administrator. Keep credentials, setup codes and any private field evidence off the projector.
2. Open [the dashboard](http://127.0.0.1:8000). Select Velachery. Under **Simulation**, choose **Reset example**. Use a fresh browser session for the default comparison baseline. Avoid saving over an existing area profile.
3. Confirm the GIS map loads. Run `python audit_pilot.py` from the repository root to see counts for your local map snapshot. The figures below come from the [December audit](#audit-snapshot). New extracts can change them.
4. If the weather service is unavailable, present the map, scenario and single-drain optimizer. Municipal allocation waits for matching forecast periods across all areas. Never describe a rehearsal forecast as live.

## Five-minute route

| Time | What to do | What to say |
| --- | --- | --- |
| 0:00–0:40 | Open Overview and choose Velachery. | We compare roads with nearby terrain and mapped channels. Purple means missing evidence. |
| 0:40–1:30 | Open GIS map. Play the 60 mm/h storm. Jump to minute 50, then use the left arrow on the time slider. | At 50 mm, 135 segments entered the review group in our snapshot. The rule also requires a surface at least 2 m below nearby terrain and a mapped channel more than 250 m away. The colour is an inspection prompt. |
| 1:30–2:10 | Under Drainage bottlenecks, locate a channel, try 100% blockage and clear it. Reset to 40%. | Removing a mapped link can disconnect parts of the network. The arrows, blockage and capacity are assumptions. Actual flow direction needs a field survey. |
| 2:10–3:00 | Open Simulation. Compare the 30 mm/h baseline with 60 mm/h for an hour. Open Optimization with ₹20,000 and an 80% target. | In our one-hectare example with 75% runoff and 0.15 m³/s clear capacity, 40% blockage leaves 126 m³ of excess. Cleaning halves the blockage and leaves 18 m³. The estimated ₹5,000 option removes 85.7% of the excess. |
| 3:00–3:50 | Open Municipal. Change the shared budget, inspect the three areas and download the printable plan or CSV if available. | This is a separate six-hour forecast exercise. The planner compares 216 combinations to minimize total excess. Inspection leads come from network connectivity. They do not authorize spending at a specific channel. |
| 3:50–4:30 | Open Data quality. Then open Simulation and scroll to Prediction playground. | The model comparison uses fictional data. We need independently verified flooded and dry observations before measuring real prediction accuracy. |
| 4:30–5:00 | Switch to Pallikaranai and show GIS map coverage. | Only 64 of 2,460 road segments could be screened in this snapshot. A blank or unclassified road must never be treated as safe. |

## Audit snapshot

17 December 2026 · [Application revision](https://github.com/JoshikaCB22/DRAINWISE-AI/commit/e6f491beddb54d99e4112819e2d0d278c08674e0)

| Pilot | Road segments | Screenable | Review first at 60 mm |
| --- | ---: | ---: | ---: |
| Velachery | 2,811 | 2,802 | 135 |
| Madipakkam | 2,303 | 2,300 | 68 |
| Pallikaranai | 2,460 | 64 | 0 |
| Total | 7,574 | 5,166 | 203 |

The feature rebuild used cached geographic layers and four historical rainfall windows, covering 336 hours on one shared rainfall grid. The 2,544,864 street-hour combinations are inputs. The 26 historical reports produced 108 possible location matches. The audit had no verified label export.

- The clean web build passed 66 JavaScript tests. The Python environment with optional ML and geospatial packages passed 108 tests with no skips.
- Chromium exercised all 11 administrator views at 1280 and 390 px against a local FastAPI server. The rehearsal checked first setup, sign-in, saved scenario persistence across restart, the map, optimization, HTML and CSV downloads, and suppression of municipal exports during a simulated weather outage. Opening a view does not exercise every control.
- All three live weather requests separately returned six forecast hours during the audit. The repeatable browser check supplies 60 mm per hour for six hours to every pilot. With default settings it expects three cleaning actions costing ₹15,000 together and ₹5,000 unspent.
- Docker and the pinned PostGIS service were unavailable in this environment. Fresh upstream map, terrain and archive downloads were not retested. See [deployment checks](DEPLOYMENT_CHECK.md).

## Repeat the browser rehearsal

After the native pilot has downloaded its layers, run these commands in the same virtual environment from the repository root.

```sh
npm ci
npm run build
python -m pip install playwright
python -m playwright install chromium
python scripts/rehearse.py
```

The script copies application code, the built bundle and geographic and rainfall inputs into a temporary directory. It rebuilds the feature database there, creates a temporary administrator and uses a free loopback port. It leaves existing accounts, observations, assignments and scenarios untouched. It deletes the temporary workspace on exit. Use the final success message as the check. Docker-only setups store their layers in a separate volume.

## Remaining work, in order

1. [Verify street observations](PREDICTION_READINESS.md) with exact hours, geometry checks and independent reviewers. Preserve dry controls and hold out unseen roads and the latest labelled event. Report performance only after independent evaluation.
2. [Resolve the water-level date discrepancy](STORMS_2025.md) and check rainfall accumulation periods. Obtain missing channel coverage, especially in Pallikaranai.
3. Measure actual flow direction, catchment connections, capacity, blockage and downstream effects. Validate intervention costs and effects with engineers before making operational recommendations.
4. Run the [clean Docker and PostGIS checks](DEPLOYMENT_CHECK.md) on the intended host before promising container portability.
