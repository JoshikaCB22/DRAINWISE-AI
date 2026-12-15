# Verify a clean deployment

Run this from the repository root with Python 3.10+, a local Docker daemon and Docker Compose v2 supporting `up --wait` and `--wait-timeout`. Docker Desktop must allow mounts from the temporary directory.

```sh
python scripts/check_deployment.py
```

The check builds the application from source, downloads pilot inputs and starts the optional PostGIS service. Allow up to 20 minutes per startup after the build. Internet access is required. An unavailable map or rainfall provider can prevent startup.

The check uses a temporary build directory, unique Compose project, fresh volumes, loopback port and random credentials. It leaves the working project's data and credentials alone.

1. Validate the Compose configuration and wait for both services.
2. Set up the administrator and load the areas, Velachery map and rainfall.
3. Save a scenario, replace the app container and sign in again with a fresh session. Verify the saved scenario matches.
4. Import the Velachery layer into PostGIS twice. Both row counts must match the source feature count. The app's own data remains in SQLite.
5. Remove the temporary project's containers, volumes and local build image on normal exit or test failure. Downloaded base images and build cache may remain.

A successful run prints both the scenario and PostGIS results and exits with status zero. Avoid sharing container logs because the first launch prints a setup code.
