# Verify a clean deployment

Run this from the repository root with Python 3.10+, a local Docker daemon and Docker Compose v2 supporting `up --wait` and `--wait-timeout`. Docker Desktop must allow mounts from the temporary directory.

```sh
python scripts/check_deployment.py
```

The check builds the application from source, downloads pilot inputs and starts the optional PostGIS service. Allow up to 20 minutes per startup after the build. Internet access is required. An unavailable map or rainfall provider can prevent startup.

The check uses a temporary build directory, unique Compose project, fresh volumes, loopback port and random credentials. It leaves the working project's data and credentials alone.

1. Validate the Compose configuration and wait for both services.
2. Set up the administrator and load the areas, Velachery map and rainfall. Check both custom model responses and confirm simulated peak depths of 14.4 cm before intervention and 1.44 cm after desilting.
3. Save a scenario, replace the app container and sign in again with a fresh session. Verify the saved scenario matches.
4. Import the Velachery layer into PostGIS twice. Both row counts must match the source feature count. The app's own data remains in SQLite.
5. Remove the temporary project's containers, volumes and local build image on normal exit or test failure. Downloaded base images and build cache may remain.

A successful run prints both the scenario and PostGIS results and exits with status zero. Avoid sharing container logs because the first launch prints a setup code.

## Check the SQL without Docker

With Node.js 24 and the three pilot GeoJSON files already in `data/`, run these commands from the repository root.

```sh
npm ci --prefix scripts/postgis --ignore-scripts
npm test --prefix scripts/postgis
```

This uses experimental PGlite PostGIS only for testing. It copies the pilot layers into an in-memory filesystem and executes `load.sql` twice per area. The harness removes the psql error directive and substitutes the three fixed area names. It checks row counts, IDs, areas, kinds, snapshot timestamps, geometry validity, coordinate system and positive lengths after each round. It never connects to an existing database.

The embedded test uses PostgreSQL 19 and PostGIS 3.7. The Docker check above is still needed for the pinned PostgreSQL 16 and PostGIS 3.4 image, permissions, mounts, startup and persistence.
