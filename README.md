# Drainwise AI

**Which streets need inspection, and which drain repairs fit a municipal budget?** Drainwise combines map screening for Velachery, Pallikaranai and Madipakkam with a separate water-balance simulation for comparing six repair options.

[**Open the live demo**](https://drainwise-ai-chennai.chicsequoia2048.chatgpt.site) · [**Download the offline demo**](https://github.com/JoshikaCB22/DRAINWISE-AI/raw/refs/heads/main/demo/Drainwise-demo.html) · [Full dashboard](#start-with-docker-desktop) · [Evaluator walkthrough](DEMO.md) · [Deployment checks](DEPLOYMENT_CHECK.md)

## Try it in one minute

1. Save [Drainwise-demo.html](demo/Drainwise-demo.html) using **Download raw file** on GitHub, then open the saved file in a browser. No ZIP, server, account or network connection is needed once downloaded.
2. Select **Start demo**. The first step uses the December 2026 Velachery snapshot. The next three steps follow a fictional storm. Use **Resume** if reduced motion is enabled.
3. Pause at **Watch drainage** and move the slider to minute 60. The simulated peak falls from 29.57 cm to 3.77 cm after desilting. **Choose a repair** shows why ₹12,000 is the cheapest option that meets the 80% reduction target.

| Simulated drainage replay | Repair comparison |
|---|---|
| ![Water depth before and after desilting](screenshots/replay.png) | ![Six repair prices and simulated peak depths](screenshots/repairs.png) |

The offline file is a read-only tour. For the interactive map, custom model inputs, inspection records and exports, use the dashboard below.

**Evidence limits.** Road colours prioritise field checks. Areas with missing channel data have unknown coverage. Random Forest and XGBoost use synthetic storms and sites. Both see the full hour of rain. No verified Chennai forecast accuracy or public safety warning is available. See the [data audit](DEMO_AUDIT.md), [model comparison](experiments/ponding/README.md) and [training requirements](PREDICTION_READINESS.md).

## Architecture

```mermaid
flowchart TD
    A[OpenStreetMap and elevation] --> B[Pilot preparation]
    C[Historical ERA5 rainfall] --> B
    B --> D[GeoJSON and SQLite]
    D --> E[FastAPI]
    F[Open-Meteo estimates] --> E
    G[React and Leaflet] <-->|Local HTTP| E
    E --> H[Simulation and planning]
    H --> I[Water balance and OR-Tools]
    H --> J[Synthetic ML models]
```

The local app stores accounts and pilot records in SQLite. PostGIS is an optional staging service. The single-drain optimizer targets excess volume under steady rain. The custom storm planner compares peak depth over four 15-minute periods. The municipal planner shares one budget across three areas and requires aligned weather estimates.

## Start with Docker Desktop

From the repository root, with Docker Desktop running in Linux container mode, run:

    docker compose up --build

The first build needs internet access. The app downloads Chennai pilot extracts, the terrain tile and four rainfall windows. It then builds the historical feature database. The web server starts when preparation finishes. No API key or .env file is needed for the default pilot.

1. On a fresh volume, wait for **First launch only** and open [the dashboard](http://127.0.0.1:8000). Returning users can sign in when [health](http://127.0.0.1:8000/health) shows ready.
2. Enter the temporary code printed in your terminal and choose a private password for **admin**. Keep the terminal output private. This code expires in 30 minutes and cannot be reused after setup. If it expires before account creation, run docker compose restart app and check docker compose logs app for the newest code.
3. Sign in as admin. Use Administration to create the other accounts.

The application binds to the host loopback interface. Keep it local. To change the port, copy .env.example to .env and set DRAINWISE_PORT to a free port. Use the new port in the browser. This does not configure public hosting or TLS.

### Storage and recovery

- Docker uses the pilot_data named volume at /app/data. It is separate from an existing non-Docker data folder. The build excludes local records, photos, secrets and node_modules.
- Ctrl+C stops the foreground app. Use docker compose up to resume. Rebuilding the image keeps the volume under the same Compose project name. Do not use docker compose down -v unless you intend to delete stored data.
- For a private backup, stop the app with docker compose stop app, run docker compose cp app:/app/data ./drainwise-backup and then docker compose start app. Store the backup securely. It includes private evidence and account information.
- If downloads fail, check docker compose logs app and rerun the startup command. Check readiness with docker compose ps and http://127.0.0.1:8000/health. The default container serves the dashboard, simulation, OR-Tools planner and evidence workflow. Optional offline model evaluation and GDAL satellite analysis use the separate local instructions below.

## Start without Docker

With Python 3.12 and Node.js 22 with npm installed, run from the repository root in a Python virtual environment:

    python -m pip install -r requirements.txt
    python dashboard.py

At first launch the terminal prompts twice for a private 12–256 character password for the username **admin**. Input stays hidden. There is no default password. If starting uvicorn directly, run python accounts.py beforehand.

Open http://127.0.0.1:8000 for the dashboard or /docs for the API. First launch downloads npm dependencies, three OSM extracts, the elevation tile and four ERA5 windows. Rerun after an interrupted download. Existing generated inputs are reused. After updating an extract manually, rerun terrain.py and drainage.py. Run npm ci after changing JS dependencies.

Switch areas, select a mapped feature and explore rainfall by event and hour. Map geometry is a fixed snapshot. The weather card compares model precipitation with the example drain independently of street screening. Run python -m unittest for tests.

## Rebuild the offline demo

With Node.js 22 and npm, run the following from the repository root.

    npm ci
    npm run demo

Open `dist/Drainwise-demo.html`. The build embeds the public tour and styles in one file. To refresh the downloadable copy, replace `demo/Drainwise-demo.html` with the tested build. With Python Playwright and Chromium installed, `python scripts/check-demo.py` exercises the tour with networking disabled. Set `CAPTURE_DEMO=1` to refresh both screenshots.

## Further reading

[Six-phase plan](PLAN.md) · [Pilot audit and remaining work](AUDIT.md) · [External data review](EXTERNAL_DATA.md)

## Earlier lightweight atlas

For the original standalone map use the following commands after generating the pilot layers. Stop the dashboard first because both servers use port 8000.

    python -m unittest -v
    python serve.py

Open http://127.0.0.1:8000 and select a study window. Toggle the road layer and select a line to see its original OSM way. A blank channel layer indicates missing coverage in this query. The lightweight atlas does not run ML models.

## Refresh data
Run sequentially. Each successful run replaces that area's local snapshot. Archive previous files if needed.

    python pilot.py Velachery
    python pilot.py Pallikaranai
    python pilot.py Madipakkam

For an offline rerun use e.g. python pilot.py Velachery --input data/Velachery.json with the original Overpass response. Outputs use WGS84 longitude, latitude. Approximate windows include whole intersecting ways and may overlap. Do not sum counts as unique streets. Way order does not establish hydraulic direction. Shared nodes determine splits within each extract. Segment IDs are snapshot-specific.

Data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), provided under [ODbL](https://opendatacommons.org/licenses/odbl/1-0/) via Overpass. The included derived geographic layers, where distributed, are also ODbL. See pilot.py for query filters. Raw and derived data stay out of Git.

## Optional PostGIS staging
This optional service reads geographic extracts from the host data folder. It does not replace the dashboard SQLite stores. If using Docker-generated layers, first copy each required file to the host, for example docker compose cp app:/app/data/Velachery.geojson ./data/Velachery.geojson after creating the data directory. Set POSTGRES_PASSWORD to a private random value in .env and run:

    docker compose --profile postgis up -d --wait db
    docker compose --profile postgis exec -T db psql -U postgres -d drainwise -v area=Velachery -f /load.sql

Repeat the second command for each remaining area. Use only trusted generated files. Loads are transactional and skip existing snapshot IDs. Keep estimated and verified observations separate by evidence and source. Check channel identity before attaching observations. Review the summarized counts against the importer.

## Historical rainfall

Run `python rainfall.py` for 3–7 December 2023 or supply inclusive IST dates with `--start YYYY-MM-DD --end YYYY-MM-DD`. Replay locally with `python rainfall.py --input data/rain_2023-12-03_2023-12-07.json` using matching dates. Files under data/ are generated locally.

The JSON preserves the request and raw response. The CSV records trailing 1, 3 and 6 hour precipitation in mm at each hourly UTC endpoint, with IST equivalents at half past the hour. A prior day supplies history. Missing measurements leave affected totals blank. Gaps in timestamps stop the import. These are endpoint windows, not midnight-to-midnight totals.

Source: [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api), ECMWF ERA5 via Open-Meteo, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Derived sums use total precipitation. The pilot window centres all returned the same grid point (13.00 N, 80.25 E) for this storm. Treat these as one regional series with three area references. Do not count duplicate hours as independent observations, infer street rainfall differences or join against news publication times. Historical reanalysis cannot substitute for an operational forecast.

## Surface elevation and relative lows

Generate all three pilot road layers first. In your Python environment run:

    python -m pip install Pillow
    python terrain.py
    python serve.py

Select Review terrain at http://127.0.0.1:8000 or open data/<area>.terrain.geojson in QGIS. Re-run after changing road extracts. The first run downloads the checksum-pinned N12E080 tile. For offline use place the same GeoTIFF at data/N12E080.tif.

The script samples each road at vertices and intervals up to 15 m, retaining distinct nearest raster cells. Surface and minimum are in metres. Absolute grade is endpoint height difference divided by full road length times 100. Leave it missing for roads under 60 m, fewer than three cells, coincident endpoint cells or missing heights. This is an average surface proxy and cannot determine drain direction.

Relative height is the median of each sampled cell's difference from eight surrounding samples roughly 150 m away. Amber marks a provisional threshold of −2 m or lower. Missing neighbourhood coverage leaves that flag unknown. These screening choices need field calibration. Buildings, vegetation and elevated structures affect the surface. No flood occurrence or water depth is inferred. Counts refer to segments in overlapping windows.

[Copernicus Digital Elevation Model](https://registry.opendata.aws/copernicus-dem/) GLO-30 accessed 2026-12-12. Contains modified Copernicus DEM data (2021 release). See the linked licence before redistribution. Road geometry © OpenStreetMap contributors, ODbL. Generated layers stay local.

## Buffered drainage coverage

The dashboard and feature database use [channel-source.json](channel-source.json), a compact extract of OSM drains, ditches and canals from [Geofabrik Southern Zone, 12 December 2026](https://download.geofabrik.de/asia/india/southern-zone/). The file is a derived database © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), distributed under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The PBF replication time and SHA-256 are stored separately from the road snapshots. Each search extends 0.004° on every side, about 430–445 m here. Ways crossing the box are retained whole, including lines with no node inside. Network link counts include peripheral geometry. The original road windows, segment IDs and terrain inputs remain independent.

| Area | Previously screenable | Now screenable | Still incomplete | Links including buffer |
|---|---:|---:|---:|---:|
| Velachery | 2,007 | 2,802 | 9 | 18 |
| Pallikaranai | 0 | 64 | 2,396 | 6 |
| Madipakkam | 1,456 | 2,300 | 3 | 15 |
| Total records | 3,463 | 5,166 | 2,408 | 39 |

Results use 12 December 2026 road extracts. Search-boundary flags fell from 2,202 to 13. One remaining boundary flag overlaps a missing-channel record. All five waterway ways near Pallikaranai lie outside its original box. Only road midpoints within 250 m of these mapped lines receive local proximity data. Unmapped infrastructure remains unknown. Where interior channels exist, distances beyond 250 m describe the nearest line in the expanded extract and could overstate true distance. This screening cannot establish drain capacity or flood probability.

With the dashboard stopped, rebuild an existing pilot using `python drainage.py`, `python features.py --events events.csv` and `python audit_pilot.py`. Native startup checks for changed source metadata. The bundled file covers channels only. A fresh installation still needs road, elevation and rainfall inputs. Original raw road extracts and optional PostGIS staging retain their original extent.

To refresh the derived channel inventory, obtain a complete regional OSM PBF covering all three expanded boxes including referenced nodes. Check its publisher checksum. Install `python -m pip install osmium==4.4.0 shapely` and run `python extract_channels.py PATH_TO_REGIONAL.osm.pbf` on Python 3.12. The result in `data/channel-source.json` takes priority over the bundled version. Review it and rebuild as above. Preserve the old version for reproducibility. The archived source was `southern-zone-261212.osm.pbf`, publisher MD5 `be60dfc7680c6b20c5c39cba826ee97b`.

## Drainage network review

After downloading the three pilot extracts, run:

    python -m pip install networkx==3.4.2
    python drainage.py
    python serve.py

Select Drainage network in the atlas. Regenerate after each extract refresh. Each data/<area>.drainage.geojson contains channel lines followed by node points, plus a summary. The group identifier is the smallest node ID in that connected component. Points outside the study window remain flagged because the source includes complete ways.

Each window has its own undirected NetworkX multigraph. Shared OSM endpoint IDs connect channels. Crossings without shared IDs stay separate. The summary lists pairs of endpoints in different groups within 50 m for manual review only. No edges are added. Endpoints may reflect boundaries, unmapped pipes or real outlets.

Lines are sorted by the number of previously connected unordered node pairs separated by deleting that segment. A cut link has no mapped alternative route. This measure depends on map completeness and segmentation. Use it to check connectivity, never to infer hydraulic overload, prioritize construction or estimate flood risk. Flow direction, outlet levels, discharge and capacity need independent evidence. Empty extracts are marked as unknown coverage.

Derived geometry © OpenStreetMap contributors, ODbL.

## Street-hour feature dataset

See the [Chennai evidence review](EVIDENCE.md) for source links, candidate counts and unresolved locations.

After generating all three pilot extracts, run these in order with the dependencies above.

    python terrain.py
    python drainage.py
    python history.py
    python rainfall.py
    python features.py

Use the optional --rain argument with a different generated rainfall CSV. Open data/features.sqlite with a SQLite viewer. This local analytical export is independent of PostGIS. A successful build replaces the previous export.

```sql
SELECT area, name, end_ist, surface_m, grade_pct, precip_6h_mm,
       channel_distance_m, density_km_km2, channels_missing, edge_window,
       land_cover, built_up_pct, water_distance_m
FROM street_hour
WHERE area = 'Velachery' AND end_ist = '2023-12-04T12:30:00+05:30'
ORDER BY id LIMIT 20;
```

- streets stores one row per snapshot segment. Coordinates are the midpoint along the road in a local planar approximation at 13° N. Distances are from that midpoint to the nearest eligible mapped channel polyline in the expanded extract. Density is mapped channel kilometres clipped to a 250 m disk divided by disk area in square kilometres.
- channels_missing means no usable channels in the extract. Both metrics then stay NULL. Zero density only means no mapped length within the disk. edge_window flags disks extending outside the study window. More distant channels outside the extract may also affect nearest distances. These flags and terrain_status indicate limitations, not calibrated confidence.
- rainfall joins by area in the street_hour view. The key is segment id plus end_utc. Keep shared storm and grid hours together in evaluation. grade_missing and rain_incomplete expose missing grade and six-hour totals.
- reports and review hold source evidence separately. Only join review for manual checks using id and snapshot. Never use report matches as predictive features or ground truth. The map snapshot postdates the storm. Verify historical conditions before training. No capacity, flood probabilities or dry labels are inferred.

### Street land cover

Click a road on the map to inspect its midpoint. Rebuild older databases with
`python features.py --events events.csv` while the dashboard is stopped.

- `land_cover` is the most frequent class among pixel centres within 100 m. Ties show Mixed.
- `built_up_pct` is the percentage of those pixels classified as built-up (50). This proxy can miss pavement and does not measure impervious area directly.
- `water_distance_m` approximates the shortest distance to a permanent water pixel (80), measured to its edge in a local projection. Zero means the midpoint touches or lies inside that class. This is independent of mapped channels and temporary flooding.
- Missing data or crop boundaries that prevent a reliable result yield NULL. Only the two numeric fields enter the model. They are masked through 2021 to avoid using later observations from that year. Historical evaluation still uses retrospective maps.

The bundled zlib-compressed byte grid preserves the native 10 m classes.
To regenerate it, install rasterio and run `python landcover.py` using the
checksum-verified N12E078 source in water.py.
[ESA WorldCover v200](https://doi.org/10.5281/zenodo.7254221),
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium.

## Four-event historical build

Generate the terrain and drainage layers first. Refresh the [evidence review](HISTORY.md) and fetch each rainfall window once.

    python history.py
    python rainfall.py --start 2021-01-05 --end 2021-01-07
    python rainfall.py --start 2021-11-10 --end 2021-11-12
    python rainfall.py
    python rainfall.py --start 2024-10-14 --end 2024-10-16
    python features.py --events events.csv

The last command replaces the single-window SQLite export. It requires distinct, non-overlapping periods with full hourly coverage per area. In street_hour, storm identifies the selected time window for grouping and evaluation. It is NULL in single-file mode. Keep this identifier out of predictor columns. Reports remain separate from the hourly view.

## Satellite evidence audit

See the [October 2024 radar change map and uncertainty review](RADAR.md) for the two-date pixel comparison.

For the [Sentinel-1 timing and footprint audit](HISTORY.md#sentinel-1-follow-up-13-december-2026), install the optional dependency with `python -m pip install shapely==2.1.2` and run `python radar.py`. Compare `data/radar.csv` with the [saved inventory](radar-inventory.csv). This separate metadata check leaves the training database unchanged.

After building features.sqlite install GDAL command-line tools with gdallocationinfo on PATH. Run:

    python satellite.py
    python visibility.py

The first script queries Element 84 Earth Search for Sentinel-1 GRD and Sentinel-2 L2A over the combined pilot bounding box within each IST event window. Inspect data/scenes.json for query URLs, timestamps, catalog links and optical asset URLs. A missing catalog match describes this search only. The second script caches Sentinel-2 scene classification rasters and writes data/visibility.csv at segment midpoints. Rerun after refreshing streets. No scene class is used as a training label. See [the audit](HISTORY.md).

## Current weather

GET /api/weather/{area} queries [Open-Meteo](https://open-meteo.com/en/docs) for model precipitation near each pilot centre. The first value covers 15 minutes. The next six values cover hourly intervals ending at the displayed IST times, including the hour in progress. They are regional estimates, not street observations. No API key is required for the non-commercial pilot.

The server caches each area for up to five minutes and rejects current estimates aged 45 minutes or more, incomplete forecasts and invalid amounts. The weather card refreshes automatically while open. A failed request displays an error and retries after one minute. The historical ERA5 selector and static maps remain independent of this feed.

## Interactive drainage simulation

In the dashboard, scroll to **What if it rains?** Adjust the six sliders to compare incoming runoff with available capacity for a single hypothetical catchment. The scenario resets when changing pilot area. It uses no map-derived capacities or forecast inputs.

- Incoming flow (m³/s) = intensity (mm/h) × area (ha) × runoff fraction / 360.
- Available flow (m³/s) = unblocked capacity × (1 − blockage fraction).
- Excess volume (m³) = positive difference in rates × duration in seconds.

For 60 mm/h over one hectare with 75% runoff, inflow is 0.125 m³/s. Applying a hypothetical 40% reduction to 0.15 m³/s leaves 0.09 m³/s. The difference over one hour is 126 m³. The comparison removes the blockage while keeping everything else fixed.

The linear capacity loss and immediate constant runoff are illustrative assumptions. The example omits storage, travel times, backwater and network interactions. Do not interpret excess as measured ponding, flood probability or a maintenance recommendation. Run `node --test ui/scenario.test.mjs` to verify the calculations.

## Minimum-cost intervention example

Install the updated requirements and restart dashboard.py. Under What if it rains?, enter a rupee budget and select a percentage reduction in excess volume. POST /api/optimize validates the six simulation inputs plus budget and target. Google OR-Tools CP-SAT selects exactly one of six plans, minimizing cost subject to budget and residual excess volume constraints.

Cleaning (₹5,000) removes half the blockage. Desilting (₹12,000) removes 90%. They are mutually exclusive. A capacity upgrade (₹40,000) adds 0.10 m³/s before blockage and can be combined with either. Doing nothing costs zero. These are hypothetical costs and effects for one drain, with no field calibration. The target concerns excess volume only. It does not measure flood probability.

If no plan fits the budget, the comparison gives the minimum feasible cost when one exists. If none meets the target, increasing the budget alone cannot help. Zero initial excess requires no intervention. With the initial simulation and 80% target, cleaning reduces 126 m³ to 18 m³. A 100% target requires desilting at the lowest example cost.

## Street screening layer

Select Street screening and adjust the map intensity slider. It shares rainfall intensity and duration with the simulation. Rainfall depth is intensity × minutes / 60. Live and historical weather do not alter these inputs. Select a road to inspect its classification. Switch to Terrain only to view low surfaces independently of drainage coverage.

The screening order is deliberate:

1. Purple indicates missing relative elevation, missing channel data or a 250 m search disk extending beyond the extract boundary. These segments stay unclassified.
2. Coral marks segments for review when the example rain depth reaches 50 mm, the estimated surface is at least 2 m below surrounding samples and the nearest mapped channel is more than 250 m from the segment midpoint.
3. Amber marks remaining relative lows with sufficient coverage. Blue-grey represents other screened roads.

These thresholds illustrate a configurable research question. They have no calibrated relationship to flood probability. A distant mapped channel can reflect missing mapping. A nearby one does not prove adequate drainage. The map cannot identify safe routes. Run node --test ui/screen.test.mjs for the classification checks.

## Street assessment and reporting

Open Reports to compare input coverage and review counts for the same scenario across all pilot windows. Search by road name or segment ID and filter by coverage category or area. Review ranks span all windows, ordered by lowest relative elevation first with segment ID as the tie breaker. Filters preserve ranks. These are candidate segments for field review, not verified flood locations. Overlapping extracts may represent parts of the same street.

Download CSV includes all filtered matches, including rows beyond the current page. Print assessment includes area summaries, the scenario, the applied filters and up to the first 20 matches. Choose Save as PDF in the browser to keep a copy. Coverage describes data availability only. The dashboard exposes reports to officers and administrators. All signed-in users can access the underlying map layers. Run node --test ui/report.test.mjs to test ranking and export.

## Offline ML evaluation

The dashboard continues to use screening rules. No model has been trained on verified Chennai observations. Run the four-event build before validating labels.

1. Copy labels-template.csv to data/verified.csv. Use the exact segment ID and snapshot from streets. Supply an exact UTC observation hour with Z or +00:00, outcome dry or flooded, an HTTPS evidence URL and two distinct reviewer IDs. Set geometry_checked to yes only after both reviewers confirm the historical location. Require direct evidence for both outcomes. Never round publication times or assume missing reports mean dry streets.
2. Run python ml.py for a metadata and coverage check. The software cannot confirm source authenticity or independent review. Exclude duplicate or overlapping road geometry manually, including changed OSM IDs.
3. For optional offline experiments use Python 3.12 and the commands below. Keep the labels and outputs under the ignored data directory.

       python -m pip install -r requirements-ml.txt
       python -m unittest test_ml -v
       python ml.py --evaluate

For a geographic and temporal check, run python ml.py --holdout-area Velachery --evaluate. This tests only the selected area in the latest labelled event and excludes all labelled ways from that area during training. Each successful evaluation replaces the local JSON report. Archive previous results before repeating.

The evaluation requires two earlier events after excluding OSM ways represented in the latest labelled event. Both training and test sets must include both outcomes. These are minimum structural checks. Review event diversity, sample size and reporting bias separately. Use a fresh unseen event if tuning based on these results.

The target is the street outcome one hour after the rainfall endpoint within the same event. Ten inputs cover prior precipitation and static geography. The pipeline masks unreliable channel fields and learns median replacements from training rows only. Entirely missing columns receive zero in both splits. Later map snapshots and retrospective ERA5 data limit interpretation. No report counts, screening bands, storm identifiers or scenario values enter the predictors.

The local data/evaluation.json report compares Random Forest and XGBoost with a constant training-prevalence baseline. It includes average precision, trapezoidal PR-AUC, ROC-AUC, Brier score, F1, precision and recall at 0.5, and five equal-width calibration bins with empty bins omitted. SHAP contributions explain individual model outputs in probability units for Random Forest and log odds for XGBoost. Contributions are associations, not causes. The test fixture is synthetic, stays in memory and supplies no evidence of Chennai accuracy.

## Field observations and review

Run python dashboard.py on localhost. Select a road on the map or use the segment dropdown. Record the actual observation time in IST, flooded or dry condition and optional depth in centimetres. Provide an HTTPS evidence URL or a JPEG/PNG photo (up to 5 MB and 20 megapixels). The app re-encodes a resized JPEG for review. Retain the original privately. Use consented, non-identifying images only.

Records and photo copies persist in data/observations.sqlite outside the regenerated feature database. Back up this file privately. The queue spans all areas. Check the evidence, time, outcome and historical road alignment before confirming. A different reviewer ID must complete approval. Reject incorrect pending entries and resubmit corrected observations. Final decisions are locked. Reviews use signed-in accounts. Older observations with no authenticated submitter are read-only and excluded from ML export.

Export ML labels downloads verified.csv for approved records passing the individual checks in ml.py. Build the four-event database first. Photo-only observations, times outside the event coverage, mismatched snapshots, missing preceding rainfall and non-hourly UTC timestamps cannot be exported. For example, 12:30 IST is 07:00 UTC. Never adjust actual time to force a match. Retain new events for later coverage expansion. Run python ml.py --labels PATH_TO_CSV to check whether the export also meets the training split requirements. Approval never triggers training.

## Import historical observations

1. Sign in as an administrator and open **Observations**. Select a road, expand **Import historical observations from CSV** and download the template. Selecting a road fills its segment ID and map snapshot in the first row.
2. Keep the header and supply one observation per row. Use UTF-8 CSV, up to 500 rows and 1 MB. Enter the exact ISO time with a timezone in `observed_utc` (for example `2023-12-04T08:30:00+05:30`), `dry` or `flooded`, and an HTTPS evidence URL. Leave unknown depth blank. If supplied, depth in centimetres must be zero for dry and positive for flooded.
3. Choose the file to preview normalized UTC times. Correct any errors and select the file again. The app checks repeated segment/time pairs in the file and active submissions. One invalid row prevents the entire batch from being saved.
4. Confirm the import. Each record enters the pending queue under your account. Two other reviewers must check the evidence independently. Importing a URL checks its format only. It does not verify the source or train a model.

## Check ML training readiness

Administrators and municipal officers can open **Observations → ML training readiness** and select **Refresh** after data changes. The report uses the default all-area split from `ml.py`. It reserves the latest event with eligible observations for testing and removes earlier observations on the same OSM ways from training. Training needs two earlier events after removal. Both sets need explicit dry and flooded observations. Expand the exclusions to see why approved records were skipped. A passing check only means the dataset meets the minimum split requirements. It does not train a model or establish accuracy.

The missing observations panel counts each missing condition once per split. A new training observation can also cover a missing earlier event, so the panel uses the larger of those two training gaps and adds the missing test conditions. When the current test event lacks two earlier windows, the panel proposes the latest loaded event and assumes distinct test roads. New road overlaps, later events or unresolved conflicts can change the result. Only independently supported observations count.

### Evidence by event and area

Under **Observations → ML training readiness**, administrators and officers can inspect all event and pilot area combinations, including those with zero observations. Refresh after importing an event. Event membership uses the observation date in IST. Observations outside the loaded windows appear separately. Hiding a rainfall layer does not remove its records from these checks.

Select a populated row to view its submissions, review stages and exclusion reasons. **Clear area and event** removes this filter. Export always checks all records across all areas and events.

- Approved includes both eligible and excluded records. Dry and flooded counts use only eligible observations. Ways counts distinct OSM ways among eligible observations within one row.
- Dry plus flooded equals train plus test plus withheld. Withheld records share a way with the latest labelled event. A row can have eligible observations even when the overall training or export checks fail.
- Zero observations is a collection gap. It provides no evidence that the location stayed dry.

## Import another historical event

1. Build the baseline with `python features.py --events events.csv` and sign in as an administrator.
2. Under Administration → Historical rainfall datasets, enter a unique ID such as `dec2023-extra` and inclusive start and end dates in IST. Choose 1–31 completed days outside all existing windows.
3. Select **Import rainfall**. Open-Meteo must return complete ERA5 hourly totals for all three pilot areas, including enough preceding hours for rolling totals. Recent days may still be unavailable.
4. After success, save any unfinished work and reload. Select the event on Overview. Hiding an event affects the dashboard only.

Back up `data/event_archive.sqlite` privately. It stores the provider response, request URL, importer and time. Multi-event builds replay it automatically. Stop the dashboard before rebuilding the database. Imports are append-only and provide rainfall context only.

New submissions retain a copy of the selected road feature in the observations database. This preserves the map used at submission. Historical alignment still needs independent checks. Approved records show their ML export eligibility in the review queue. Both the observation hour and the preceding hour must belong to the same event. Overlapping pilot records block the whole export until reconciled.

## Road inspection assignments

1. As an administrator, create an active municipal officer under Administration. Select a road in GIS map or use **Locate road** on a shortlist entry. Choose **Assign selected road**, the officer and an IST due date. A segment can have one open inspection.
2. The officer opens **Inspections** to see their assignments across all pilot areas. **View segment start** opens the first archived road coordinate in OpenStreetMap. Use **Start inspection** before recording findings.
3. To complete, enter findings and an HTTPS evidence link without embedded credentials. Use a private, access-controlled link for sensitive evidence. The app stores the link and checks its format only. Completion does not create or approve an ML observation.
4. Administrators can reassign an open inspection or cancel it with a reason. Rescheduling resets the current start time and requires the assigned officer to start again. Closed entries remain read-only. Use **Refresh inspections** for other users' changes. Open items become overdue the day after their due date in India.

The queue is stored in `data/accounts.sqlite` with the road geometry and snapshot at assignment. Keep backups private. This workflow uses the dashboard only and sends no external notifications.

### In-app notifications

Open **Notifications** to review current alerts across all areas. Administrators see the team queue. Officers see only their assignments. Field investigators have no access. The unread badge counts alerts, so an unstarted inspection due today can have both an assignment and a deadline alert.

- Assignment alerts clear when work starts. Deadline alerts change at midnight IST from due tomorrow to due today to overdue.
- Completion replaces outstanding alerts. Cancellation removes alerts and reassignment moves them to the new officer.
- **Open inspection** highlights the matching record. **Mark read** and **Mark all read** save your own read state without changing the inspection. Mark all applies across filters.
- The dashboard checks for changes every minute while visible, on returning to the tab and after local updates. Use **Refresh alerts** to check immediately.

### Inspection analytics

Open **Inspections** for all-area totals. Administrators see team workload by officer and area. Officers see only their own inspections. Select a metric, officer or area to filter the queue below. The status selector narrows that queue further. The summary remains based on all records available to the signed-in account.

Completion is completed inspections divided by all non-cancelled inspections. A dash means there is no denominator. Open work includes assigned and in-progress inspections. Overdue is a subset of open work, calculated by the server using the current date in India. Workload bars scale to the largest open count in each table. Reassigned work counts under the current officer. Refresh after another user changes records or the date changes.

### Export inspection reports

In **Inspections**, refresh the queue, choose an area or officer if needed, then select the status. The queue defaults to open work. Choose **All statuses** for completion percentages. Exports use the filtered queue, while the dashboard totals above it retain their full scope.

- **Download inspections CSV** includes every matching assignment, its timestamps, road snapshot and whether completion evidence is linked.
- **Download area summary CSV** groups matching assignments by pilot area.
- **Print / Save PDF** opens the browser print dialog with the area summary and all matching records. Select Save as PDF to keep a copy.

An officer can export only their own records. Reports exclude findings, cancellation notes and evidence links. They still contain officer names and road locations. Keep them private.

## Local access controls

Use the administrator panel to create separate accounts for each participant. Keep the host and data directory private. Login sessions last up to eight hours. Disabling a user revokes their sessions. Sign out on shared machines.

| Account | Access |
|---|---|
| Administrator | Manage account activation, historical rainfall imports and visibility and submission availability. Submit, review, optimize and export. |
| Municipal officer | Inspect submissions and photos, review evidence, run optimization and export approved records and reports. |
| Field investigator | View the map and weather, submit observations and inspect personal submissions. |

Approval requires two separate reviewer accounts in addition to the submitter. Give accounts to distinct people. The app cannot confirm real-world identity. Back up data/accounts.sqlite and data/observations.sqlite together. Do not delete accounts.sqlite to reset a password. The accounts and observation histories are linked by username.

This is a local HTTP pilot. The original serve.py map preview remains separate and unauthenticated. It serves geographical layers only. Keep the pilot on loopback. Public deployment needs a separate security review, TLS, secure cookie settings and an account recovery process.

## Dashboard navigation

After signing in, use the sidebar on desktop or the navigation buttons above the title on mobile. Overview shows coverage by screening category, historical rainfall and model weather. GIS map opens a larger street workspace. Select a road and open Observations to carry that selection into the field form. Officers see the review queue instead of a submission form.

Simulation and Optimization share the drain settings for the selected area. Reports uses the current rainfall scenario. Switching pilot areas resets the scenario and unsaved field inputs. Save a field entry before switching areas. Administrators can manage accounts, event visibility and intake from Administration.

### Synthetic prediction demo

Officers and administrators can open **Simulation** and scroll to **Synthetic test only**. Choose a fictional test case, inspect its ten inputs or filter to errors. The two model scores use a 0.5 threshold. SHAP highlights the largest absolute contribution for each model, in probability units for Random Forest and log odds for XGBoost. The table always covers all 48 test cases.

The bundled replay works without optional ML packages. To regenerate it from the project root, run the following and restart the dashboard.

    python -m pip install -r requirements-ml.txt
    python synthetic_demo.py
    npm run build

The generator uses a fixed seed and an invented rule with random noise. Two fictional storms supply 320 training examples. A third uses distinct fictional road IDs. The script runs the same split and evaluation functions as the retrospective pipeline and writes only `ui/synthetic.json`. It never reads observation records or writes verified labels. Pilot area and simulation controls do not change this replay. Its metrics cannot establish field accuracy.

### Interactive synthetic playground

In **Simulation → Prediction playground**, move the last-hour rain, relative height and channel density sliders. Use **Use current settings as baseline** to compare changes in percentage points. Reset restores all three values and the baseline. The controls operate independently of the physical simulation and the real pilot.

The browser selects exact precomputed scores from 756 input combinations. Both estimators use the same 320 fictional training examples and median imputation as the replay. Rain in the preceding five hours stays fixed at 45 mm, including 25 mm in the preceding two. The details panel lists the remaining fixed values. A score change cannot establish the effect of a real drainage intervention.

With the optional ML dependencies installed, run `python playground.py` and `npm run build` to regenerate the playground. If the synthetic training data changes, regenerate the replay as well.

Each model shows a signed breakdown of the change from your pinned baseline. Rightward bars raise the score and leftward bars lower it. The dashboard computes baseline Shapley values by averaging each control's marginal change over all six slider orders. Rainfall groups the linked one-, three- and six-hour totals. The three contributions sum to the model score difference in percentage points before rounding. Pinning a new baseline returns all contributions to zero. These explanations describe synthetic model behavior only.

### Compare drainage improvements

Open **Optimization → Before and after**. The first card shows the unchanged drain. The second previews cleaning, desilting, a capacity upgrade or a combined option. Automatic mode follows the optimizer when it selects an improvement and previews cleaning otherwise. Selecting a preview leaves the budget, reduction target and lowest-cost decision unchanged.

Both cards use the same storm, runoff fraction and contributing area. The bars show excess volume relative to the original drain. In the default example, cleaning reduces blockage from 40% to 20% and simulated excess runoff from 126 to 18 m³. When the baseline has no excess, a percentage reduction is undefined. Costs and effects are illustrative. This calculation cannot establish actual flood depth or safety.

### Download an intervention report

In **Optimization → Before and after**, choose a preview and select **Download printable report** for a standalone HTML file or **Download CSV** for a spreadsheet. Open the HTML file in a browser to print or save as PDF. The downloads use the completed calculation for the current inputs. Changing the budget or target temporarily hides the controls while the planner recalculates.

The report distinguishes the preview from the optimizer’s recommendation, lists all six options and records the scenario, target, budget and UTC export time. If no option qualifies, it explains whether funding or the target is the constraint. A blank reduction percentage means the original drain had no simulated excess. These hypothetical estimates require field validation.

### Scenario history

In **Simulation → Scenario history**, officers and administrators can name and save the six current drain settings. Each save creates a new snapshot with a unique ID and a timestamp displayed in India time. The local accounts database stores each user's snapshots separately. They remain available after a refresh or pilot layer rebuild.

Choose a saved baseline and compare it with the current sliders or another saved run. The table recalculates available capacity and excess volume using the current simulator. The difference compares the right-hand column with the baseline. Changing multiple inputs at once cannot isolate the effect of a single intervention.

**Load baseline** replaces current simulation settings and updates street screening and optimization. Budget, reduction target and synthetic playground settings remain separate. **Delete baseline** asks for confirmation and removes only the selected saved copy.

### Simulated rainfall alerts

Simulation, map street screening and Optimization show the same example drain status. The banner updates when a slider changes or a saved scenario loads. It clears automatically when inflow falls to or below available capacity. At equality the panel shows the drain is at capacity.

The capacity limit in mm/h equals available capacity in m³/s multiplied by 360 and divided by contributing hectares and the runoff fraction. With default settings, the limit is 43.2 mm/h. The first whole slider value above it is 44 mm/h. Zero runoff disables the threshold. Duration changes excess volume without changing the limit.

The banner is an in-app simulation aid. It uses no live weather, sends no external notifications and cannot establish flood conditions for a mapped street.

### Weather-based capacity screening

On **Overview**, the weather card compares each precipitation interval with the example drain. The latest 15-minute total is multiplied by four to get the average rate in mm/h. Simulated excess uses only 900 seconds. Hourly forecasts are screened separately, including the hour in progress. Never add overlapping intervals together. Above-limit forecast cells and the first affected hour use IST.

Change capacity, blockage, contributing area or runoff in Simulation and return to Overview to check a different hypothetical drain. The live feed leaves manual intensity and duration unchanged. The card pauses screening during refresh or failure and rechecks when the tab becomes visible. These in-app indicators use regional model estimates and cannot establish flooding at any street. They do not send external alerts.

### Six-hour forecast chart

In **Overview → Model precipitation**, select an hourly bar with a click, tap or keyboard to see its end date and time in IST, average rain rate and simulated excess volume. The first hour includes the hour in progress. The separate 15-minute estimate is excluded from the bars.

The dashed line shows the example drain's rainfall limit. Orange bars labelled **Above limit** use the same overload calculation as the weather alert. Teal bars show the other hours. With zero runoff there is no finite rainfall limit, so the line is hidden. On refresh, the chart selects the first overloaded hour or the rainiest hour if none exceed capacity. The chart is hidden while weather data is unavailable.
