# DRAINWISE AI pilot release audit

15 December 2026 · [Reviewed revision](https://github.com/JoshikaCB22/DRAINWISE-AI/commit/da7a98dac4c39998301d69a19f0d56d3263e693c) · Chennai brief, sections 1–17

**Release decision — local demonstration only.** The three-area pilot can demonstrate road screening, evidence review, maintenance workflows and hypothetical allocation. Hold public warnings, street-level forecasts and municipal spending decisions until the validation steps below pass. This review supersedes the current-state figures in the [earlier audit](AUDIT.md), which remains a historical record.

## What was verified

The local Git metadata was damaged and a new Git clone failed certificate verification. I recovered the affected files through GitHub and matched the complete source tree to the reviewed commit's tree `1c726b0012fb2be0c162e2a08fc047dc1b27381c`. I used a separate working directory and cached pilot extracts.

| Check | Result | Scope |
|---|---|---|
| React production bundle | Passed | Existing Node dependencies, no clean installation test |
| JavaScript suite | 44 passed | Includes simulation, rankings, shared budget, exports and explanations |
| Python suite | 99 passed, zero skipped | Optional ML and raster packages plus Shapely installed |
| Historical rebuild | Passed | Rebuilt report queue and SQLite features from cached layers and rainfall |
| Chromium smoke test | Passed | Temporary officer login, seven views at 390 and 1280 px, no page-level horizontal overflow or uncaught browser errors |
| Municipal CSV | Passed | With controlled 60 mm/h forecasts and default settings, three rows allocated ₹15,000 of ₹20,000 |
| Clean Docker and PostGIS startup | Unverified | Docker and PostgreSQL tools unavailable here |
| Live service availability | Unverified | Browser test used controlled forecasts. External feeds and clean GIS downloads need separate checks |

The seven views were Overview, GIS map, Observations, Simulation, Optimization, Reports and Inspections. This was a navigation and layout smoke test. It does not establish full accessibility, security, performance or field accuracy.

## Coverage and evidence

| Pilot | Segment records | Screenable | Missing from screening | Review at 60 mm |
|---|---:|---:|---:|---:|
| Velachery | 2,811 | 2,802 | 9 | 135 |
| Madipakkam | 2,303 | 2,300 | 3 | 68 |
| Pallikaranai | 2,460 | 64 | 2,396 | 0 |
| Total | 7,574 | 5,166 | 2,408 | 203 |

Only 2.6% of Pallikaranai records pass the screening checks. Its zero review count says very little about real conditions. Missing channel evidence never establishes the absence of a drain or flooding. The 60 mm scenario is cumulative rainfall depth. Its rule flags relative lows at least 2 m below nearby samples and more than 250 m from mapped channels.

The rebuilt dataset spans four events, 336 hours, one historical rainfall grid and 2,544,864 street-hour rows. It contains grade estimates for 2,872 segments. Built-up share is a proxy for impervious cover. Repeated weather values across many streets provide limited independent information.

The 26 report references come from 13 sources. Twelve are area-only, seven have unmatched roads and seven produce 108 candidate matches. The audit had no verified CSV export. This blocks evaluation and does not establish how many private records exist in other installations.

## Findings against the project brief

| Workstream | Implemented | Still required |
|---|---|---|
| GIS and history | Three pilot areas, road and channel layers, elevation, cover, water proximity, storm archive and map filters | Verify drainage coverage and directions. Expand to Perungudi and Mudichur after pilot validation. Validate the optional PostGIS path. |
| Prediction | Ten model inputs, one-hour retrospective label checks, baseline, Random Forest, XGBoost, storm and road separation, synthetic replay | Collect independent time-stamped dry and flooded outcomes. Archive forecasts available at prediction time. Evaluate unseen storms and areas, calibration and thresholds. No validated street probabilities or four risk bands. |
| Explanation and bottlenecks | NetworkX topology, screening reasons, SHAP on evaluation cases and baseline contributions for the synthetic playground | Survey inlets, outlets, direction, dimensions, capacity and blockage. Validate connected flow, junction balance and downstream effects. Model contributions cannot locate physical faults. |
| Optimization | Single-drain OR-Tools cost minimum subject to a runoff target. The shared planner searches 216 combinations to minimize six-hour excess within budget, breaking ties by cost. | The brief calls for minimum cost subject to a validated flood-risk target. Both existing objectives use excess runoff. Validate costs, feasibility and effects with engineers. |
| Weather and alerts | Refreshing area estimates, six hourly intervals, drain profiles, overload indicators, ranking and incomplete-feed handling | Validate issue-time forecasts, device health and alert procedures. No sensor network, background forecast archive, WebSocket push or public warning service. |
| Dashboard and roles | React, Leaflet, FastAPI, local accounts, inspections, evidence review, scenario history and reports | No public read-only workflow, operational flood map, verified risk history or prediction-versus-observation dashboard. The UI uses custom CSS. |
| Deployment | Native scripts, local Compose definition and optional PostGIS profile | Verify installation from an empty volume, provider outages, backup recovery, permissions, monitoring and rollback. Keep the web app local. |

## Confirmed defects and release risks

1. **Native startup can reuse stale evidence.** In a temporary directory I set the drainage layer timestamp earlier than the feature database and made terrain, reports, events and cover newer. With downloads and build subprocesses mocked, `dashboard.prepare()` called the feature rebuild zero times. Its check covers only missing databases and newer drainage layers. This can leave historical review and ML inputs behind the displayed map. Track all source inputs and a schema version. Add tests for each changed source and an unchanged restart. Until then, back up the data and rebuild the queue and features after source changes.
2. **The weather panel depends on unrelated local layers.** In `ui/main.jsx`, the dashboard waits for both map and historical rain through one Promise.all. A failed local request returns early before the weather panel mounts. Independent area weather retries cannot repair that state. Split loading states and test a failing map and archive independently. This is a code-path finding.
3. **Reproduction and documentation gaps.** The optional radar geometry test skipped until Shapely was installed separately. Document a complete test environment. The README's older optimization instructions point to the rainfall panel. Use Optimization for single-drain planning and Overview for shared allocation. Label scenario costs and weather assumptions in every demonstration.

## Recommended sequence

1. Fix native refresh and isolate weather failures. Repeat the browser test with one local dependency failing at a time.
2. Validate a clean setup and restore on a Docker host, including the optional PostGIS service and a second startup. Preserve user-entered evidence before testing.
3. Obtain surveyed drainage and independently reviewed outcomes, starting with Pallikaranai. Keep unresolved news references out of training. Never infer dry conditions from silence.
4. Backtest on unseen events and held-out roads. Publish sample counts, prevalence, calibration, precision, recall, PR-AUC, uncertainty and failure cases. The minimum split gate alone cannot demonstrate reliability.
5. Review physical flow and intervention effects with engineers. Require acceptance criteria and named owners for alert approval, incident response and rollback before public operation.

## Repeat the checks

Use an isolated checkout with the optional evaluation dependencies and cached pilot layers. The two build scripts below regenerate local derived files. Use a copy of the data directory.

```sh
npm run build
node --test ui/*.test.mjs
python -m unittest -v
python history.py
python features.py --events events.csv
python audit_pilot.py
```

## Follow-up on the two software findings

Native startup now checks a content fingerprint covering pilot layers, channel inventory, cover, rainfall inputs, event archive, reports, review queue and feature-building code. A legacy database without the fingerprint rebuilds once. Changes to file timestamps alone no longer trigger a feature rebuild. The next native start also rebuilds a database produced directly by the standalone features script, which carries no startup fingerprint.

Map and historical rainfall now load independently with separate retry controls. To repeat the outage check, use the browser's request blocking for the selected pilot's map endpoint, rainfall endpoint and then both. Reload Overview each time. Confirm that weather remains available with a working weather feed, unblock the requests and use the individual retry buttons. Verify the map and historical event selector return without a page refresh.

These changes address findings 1 and 2. The local-only release decision and the remaining data, documentation and deployment checks still apply.
