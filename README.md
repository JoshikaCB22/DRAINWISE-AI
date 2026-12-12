# Drainwise AI
[Six-phase plan](PLAN.md) • Phase 1, Chennai GIS review

With Python 3.10+ run the following from the extracted project. If data is absent, run the download commands below first.

    python -m unittest -v
    python serve.py

Open http://127.0.0.1:8000 and select a study window. Toggle the road layer and select a line to see its original OSM way. A blank channel layer indicates missing coverage in this query. No model is trained yet.

## Refresh data
Run sequentially. Each successful run replaces that area's local snapshot. Archive previous files if needed.

    python pilot.py Velachery
    python pilot.py Pallikaranai
    python pilot.py Madipakkam

For an offline rerun use e.g. python pilot.py Velachery --input data/Velachery.json with the original Overpass response. Outputs use WGS84 longitude, latitude. Approximate windows include whole intersecting ways and may overlap. Do not sum counts as unique streets. Way order does not establish hydraulic direction. Shared nodes determine splits within each extract. Segment IDs are snapshot-specific.

Data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), provided under [ODbL](https://opendatacommons.org/licenses/odbl/1-0/) via Overpass. The included derived geographic layers, where distributed, are also ODbL. See pilot.py for query filters. Raw and derived data stay out of Git.

## Optional PostGIS staging
Create a local .env containing POSTGRES_PASSWORD set to a private random value. With Docker Compose:

    docker compose up -d --wait
    docker compose exec -T db psql -U postgres -d drainwise -v area=Velachery -f /load.sql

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
