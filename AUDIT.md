# Drainwise AI | Pilot audit, 12 December 2026

**Decision:** Suitable for a local demonstration of street screening, evidence review and hypothetical drainage interventions. Do not use it to issue flood warnings, choose safe routes, predict flood probabilities or approve engineering expenditure.

This review compares the original Chennai project brief with repository baseline 1bad733 and the fixes included alongside this report. Counts describe the local December 2026 extracts. Fresh downloads may change them.

## What the data supports

| Study window | Segments | Grade estimates | Screenable | Incomplete | Review at 60 mm | Channel links |
|---|---:|---:|---:|---:|---:|---:|
| Velachery | 2,811 | 1,055 | 2,007 | 804 | 104 | 15 |
| Pallikaranai | 2,460 | 915 | 0 | 2,460 | Unknown | 0 mapped |
| Madipakkam | 2,303 | 902 | 1,456 | 847 | 44 | 8 |
| Total | 7,574 | 2,872 | 3,463 | 4,111 | 148 among screened roads | 23 |

- Only 45.7% pass the screening coverage checks. Pallikaranai lacks channel data. Its 551 boundary flags overlap with that gap. The other two windows have 1,651 boundary exclusions. Treat incomplete coverage as unknown.
- These are segment records, not unique streets. A 60 mm example highlights a subset based on relative surface height and mapped-channel distance. The thresholds lack field calibration. Copernicus surface elevation includes buildings and vegetation.
- The SQLite view combines 7,574 segments with 336 hourly endpoints across four periods, yielding 2,544,864 rows. All three sites share one historical ERA5 grid location. Repeating the weather across segments does not create independent rainfall measurements.
- Eleven location reports produce 96 candidate matches. No verified dry or flooded street-hour labels were available in the audited workspace. The [satellite audit](HISTORY.md) found no usable midpoint classifications. A 2026 road snapshot may not represent conditions in 2021–24.

## Original requirements, page by page

| Requested area | Working today | Remaining work |
|---|---|---|
| Dashboard | Authenticated React overview, segment counts, weather and historical precipitation | Validated risk totals, actual bottleneck counts and operational alerts |
| Live flood map | Leaflet roads, channel topology, coverage and scenario filters | Verified flood history overlay and calibrated four-band risk map |
| Flood prediction | One-hour retrospective training and evaluation code | Trustworthy observations, deployment model, inference API and forecast backtests |
| Bottleneck detection | Undirected NetworkX components, junctions and cut links | Confirm outlets, direction, capacity, blockage and upstream flow. Validate physical overload and sewer connectivity |
| Explainable AI | Offline SHAP with additive checks and map filter explanations | Real prediction explanations, calibrated uncertainty and model version history |
| Intervention optimizer | OR-Tools compares six hypothetical single-drain options under a budget | Link assets to locations and validated costs. Model downstream effects. Optimize actual risk reduction |
| Historical analysis | Four selectable rain periods, source review and observation storage | Compare storms side by side and observed outcomes against archived predictions |
| Sensor monitoring | No device integration | Optional sensor ingestion, status, history and alert logic |
| Reports | Search, screening CSV, printable summary and reviewed label export | GIS download in the UI, intervention report, maintenance log and forecast history |

## Architecture and access

- Admin, officer and investigator accounts work locally. Two distinct accounts must review a submission and neither may be its author. Usernames alone do not establish independent people. There is no public role. The standalone atlas is a separate local viewer.
- SQLite and files power the app. PostGIS is optional staging and has not been integration-tested here. There is no production geospatial database connection. The interface uses custom CSS. Weather refresh uses browser polling. WebSockets, scheduled forecast jobs and optional IoT are absent.
- Remaining model inputs include waterbody distance, impervious cover, soil and land use, measured capacity, blockage and forecast rainfall available at prediction time. Modelled weather and manual scenarios stay separate.
- Current field submissions outside the four historical windows remain stored but cannot be used by the ML export yet. A photo alone is insufficient for export. An exact UTC hour, source URL, matching geometry and prior rainfall are required. Never round evidence to fill gaps.
- Docker configuration is present. A Docker daemon was inaccessible here. Startup tests used cached source files and the local Python runtime. Fresh image build, empty-volume downloads, PostGIS, recovery from backup and public hosting remain unverified. Do not expose the pilot publicly.

## Fixes and verification

1. Native first launch now prepares the review queue and event database when features.sqlite is missing. Existing custom exports are preserved. Regenerate manually after changing inputs.
2. Evaluation now includes F1, ROC-AUC and trapezoidal PR-AUC alongside average precision, Brier score, precision, recall and calibration bins.
3. The optional area holdout tests the latest labelled event in a specified area and excludes that event, the area's labelled rows and their OSM ways from training. Review overlapping geometry manually. Area membership is based on pilot windows.

The audit reran 59 Python and 14 JavaScript tests, the frontend build and Compose validation for both profiles. SQLite integrity and foreign keys passed. An isolated two-start browser check retained the account and observation. Empty labels blocked evaluation. The model tests used synthetic fixtures only. No Chennai model accuracy is established.

## Priority order for the next build

1. **Make new observations usable.** Add a controlled event import that archives road snapshots, loads rainfall for reviewed dates and reports eligibility reasons per record. Test a new event end to end without changing original timestamps or overwriting previous evidence.
2. **Close coverage gaps.** Obtain surveyed channels and outlets for Pallikaranai. Extend map extraction beyond boundaries before recomputing distances. Record measured and estimated fields separately.
3. **Collect and evaluate evidence.** Obtain independently reviewed dry and flooded examples across multiple events and areas. Compare against the prevalence baseline on unseen data. Review calibration, false negatives and sample uncertainty before considering risk bands.
4. **Validate infrastructure and deployment.** Check flow balance and intervention effects with engineering evidence. Exercise Docker on a clean machine, backup and restore, and complete security review before any wider rollout.
