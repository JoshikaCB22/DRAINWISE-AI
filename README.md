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
