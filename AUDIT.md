# Drainwise AI · Chennai pilot audit

13 December 2026 · Repository baseline `4ac1312` · Original Chennai brief, sections 1–17

**Decision — demonstrate the inspection and scenario tools locally.** The three-area pilot supports mapping, evidence review and municipal work orders. It cannot yet substantiate street flood probabilities, physical drainage bottlenecks or the cost of achieving a flood-risk target. Do not issue warnings, recommend safe routes or authorize expenditure from this prototype.

The original brief permits starting with these three areas. Perungudi and Mudichur are later expansion areas. The first research milestone is to demonstrate that unseen storms can be evaluated using independently verified street outcomes. More interface features cannot resolve missing observations.

## Follow-up after the audit

The [buffered channel rebuild](README.md#buffered-drainage-coverage) raised screening coverage to 5,166 of 7,574 records (68.2%). The 60 mm example now flags 135 Velachery and 68 Madipakkam records. Only 64 Pallikaranai records have local coverage, all based on channels outside the pilot boundary. Its interior still needs survey data. The [updated inspection shortlist](RADAR.md#road-inspection-shortlist) has three candidates. The table and priorities below preserve the pre-buffer audit baseline.

## What the data supported at the audit baseline

| Study window | Segments | Grade estimates | Screenable | Incomplete | Review at 60 mm | Channel links |
|---|---:|---:|---:|---:|---:|---:|
| Velachery | 2,811 | 1,055 | 2,007 | 804 | 104 | 15 |
| Pallikaranai | 2,460 | 915 | 0 | 2,460 | Unknown | 0 mapped |
| Madipakkam | 2,303 | 902 | 1,456 | 847 | 44 | 8 |
| Total | 7,574 | 2,872 | 3,463 | 4,111 | 148 among screened roads | 23 |

- Only 45.7% pass the screening coverage checks. Pallikaranai lacks channel data. Its 551 boundary flags overlap with that gap. The other two windows have 1,651 boundary exclusions. Treat incomplete coverage as unknown.
- These are segment records, not unique streets. A 60 mm example highlights a subset based on relative surface height and mapped-channel distance. The thresholds lack field calibration. Copernicus surface elevation includes buildings and vegetation.
- The SQLite view combines 7,574 segments with 336 hourly endpoints across four periods, yielding 2,544,864 rows. All three sites share one historical ERA5 grid location. Repeating the weather across segments does not create independent rainfall measurements.
- [22 location leads from 10 source URLs](EVIDENCE.md) yield 108 possible segment matches. Neither a report date nor a matching street name identifies an exact observation hour. No local observation database or verified label export was present. This statement is limited to the audited workspace.
- [Satellite review](HISTORY.md) found no Sentinel-1 product during the four event windows. The [October comparison](RADAR.md) used two off-event dates. Of 311 blocks with decreased return in both channels, 16 intersected permanent water mapped in 2021. No mapped road crossed a decrease block. The two shortlisted road segments crossed increases. Neither is a verified flood observation.
- The three road snapshots are from December 2026. A human must establish whether roads and drainage existed in their recorded form during the 2021–24 events. Inspection evidence and operational status remain outside the training labels.

## Nine requested pages

| Brief | Current evidence | Gap and impact |
|---|---|---|
| Dashboard | React overview with coverage, recent precipitation, hourly weather forecasts and work alerts | No validated count of high-risk streets, overloaded drains or flood alerts. Inspection notifications concern assignments only. |
| Live map | Leaflet roads, mapped channels, rainfall scenarios, radar change and permanent water context | No calibrated low-to-very-high risk bands or verified historical flood layer. The 2024 and 2021 layers are fixed when the weather changes. |
| Prediction | Street selection and manual rainfall scenarios. Offline one-hour retrospective evaluation in `ml.py` | No fitted Chennai artifact, inference API, live probability, forecast archive or historical prediction comparison. |
| Bottlenecks | NetworkX connectivity, junctions and cut links. Manual inflow and capacity example in `ui/scenario.mjs` | Graph is undirected. No surveyed inlet/outlet direction, observed blockage, routed upstream loads, sewer connectivity or verified link severity. Marsh and Okkiyam Maduvu connections remain unverified. |
| Explainability | Screening reasons and coverage flags. Offline SHAP checks for both model families | No field-validated prediction explanations or confidence estimates. Tree contributions describe model behaviour and cannot identify a physical cause. |
| Optimizer | OR-Tools selects among six combinations of cleaning, desilting and upgrade for one hypothetical drain under budget | `optimizer.py` targets reduced excess volume. The brief targets maximum acceptable post-intervention flood risk. Missing asset-specific costs, inlet options, measured effects and downstream constraints. |
| History | Four baseline events, admin rainfall imports, evidence CSV preview, road snapshots, two reviews, eligibility and split checks | Side-by-side observed outcomes and archived predictions are absent. Photo-only, off-hour or unmatched records can remain outside exports. |
| Sensor monitoring | Optional in the brief | No device ingestion, water-level history, device health or sensor alerting. |
| Reports | Street screening, assignment deadlines, evidence links, team analytics, area summaries, CSV and print layouts | Missing prediction history, intervention plan export, geographic file downloads in the UI and verified maintenance outcomes. Closing an inspection does not establish a repair. |

## Data and model readiness

The eight model inputs in `ml.py` are prior 1, 3 and 6 hour rainfall, surface elevation, relative elevation, grade, channel distance and mapped channel density. Grade exists for 2,872 records. Measured capacity, blockage, upstream flow, impervious fraction, waterbody distance and archived forecast rainfall are absent from the model. The water overlay and manual scenario settings do not supply these fields.

The live display uses modelled Open-Meteo precipitation. Historical ERA5 values are retrospective. A one-hour offset alone does not establish what was available at issue time. Save forecast issue time, valid time, provider and ingestion time before claiming prospective performance. There is no scheduled prediction service, WebSocket feed or validated alert threshold.

The pilot checks for an exact UTC hour, previous hour in the same event, matching snapshot, HTTPS evidence and distinct reviewers. Use the authenticated review workflow. A manually edited CSV can supply arbitrary reviewer names. Keep a traceable, access-controlled copy of the reviewed export. Do not round actual observations, treat missing reports as dry or use synthetic tests to claim accuracy.

The offline split holds out the latest labelled event and excludes overlapping OSM ways. At least two earlier events must remain, with both dry and flooded examples across training and in testing. Area holdout is optional. This minimum only permits evaluation. Adjacent streets, overlapping windows and multiple observations from one storm can remain correlated.

## Access, deployment and reproducibility

Administrators, municipal officers and investigators have distinct permissions. Officers see their assigned work and administrators see the team. The dashboard has no public role. SQLite serves the application and optional PostGIS staging is separate. React uses custom CSS. No external messaging or device feed is configured.

This audit reran the frontend build, **78 Python tests and 25 JavaScript tests**. SQLite integrity and foreign keys passed. A header-only label export correctly blocked evaluation. Model tests use synthetic fixtures. No accuracy, operational reliability or engineering benefit has been measured. The Docker CLI was unavailable, so this pass did not verify a clean Compose launch, PostGIS, backup restoration or hosted operation. No new browser or live-provider test was run during this audit.

Run from the repository root after preparing the local data and installing the dependencies in the README, including optional ML and satellite dependencies for full test coverage.

```sh
python audit_pilot.py
python -m unittest -q
node --test ui/*.test.mjs
npm run build
```

The audit opens `data/features.sqlite` read-only, counts coverage and checks the default split if `data/verified.csv` exists. It cannot attest to source authenticity or export freshness. Refresh the export before reassessing. A null review count means unavailable coverage. Verify changed source snapshots before comparing counts.

## Prioritized build order

1. **Collect usable outcomes and preserve provenance.** Add an event-by-area evidence matrix showing exact-hour dry and flooded counts, unique roads, missing prior rainfall, reviewer status and split exclusions. Pair field collection with documented dry controls across storms. Success means the export can be traced to original evidence and the matrix reconciles with the actual split. Data collection requires genuine external observations.
2. **Repair geographic coverage in parallel.** Obtain surveyed Pallikaranai drains, inlets and outlets. Extend channel extraction at least 250 m beyond the road study windows and recompute boundary flags. Validate road alignment by event. Report coverage changes and preserve unknown values where surveys are incomplete.
3. **Backtest before serving predictions.** Archive issue-time forecasts. Compare prevalence, Random Forest and XGBoost on unseen events and areas. Report sample counts, missed floods, precision, recall, F1, PR-AUC, ROC-AUC, Brier score, calibration and uncertainty by storm. Reserve independent data for threshold selection and final evaluation. Only publish a versioned model and SHAP view after review.
4. **Validate drainage and intervention effects.** Build a directed, surveyed graph. Check junction flow balance, outlet constraints and upstream accumulation against recorded incidents. Compare costs and downstream effects with engineers. Implement the requested risk constraint only when intervention effects are defensible.
5. **Gate wider rollout.** Validate clean setup and restoration, public read-only permissions, mobile workflows, missing-feed behaviour and alert governance. Add sensors and further areas when the pilot can be checked independently.

The strongest current demonstration follows a road from map selection to inspection assignment, evidence, review and reporting. Present the AI evaluation and hydraulic planning components with their current limitations.
