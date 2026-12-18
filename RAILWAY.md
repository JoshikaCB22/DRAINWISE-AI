# Deploy the full dashboard on Railway

Use a single Docker service linked to main. Attach a persistent volume at
`/app/data` before starting the service and assign a Railway HTTPS domain.
Use one replica. The existing application stores accounts, scenarios and
observations in SQLite on that volume. PostGIS is optional for separate spatial analysis.

Set `RAILWAY_RUN_UID=0` for a root-owned mount. The startup script changes
ownership of the mount and drops to the pilot user before loading the app.
Railway supplies PORT, RAILWAY_PUBLIC_DOMAIN and RAILWAY_VOLUME_MOUNT_PATH.
For a custom domain set DRAINWISE_HOST to the exact lowercase hostname.

Wait for /health to return 200. Initial map, terrain and weather downloads
need outbound internet. Check private deployment logs if startup fails.
The owner should enter the one-time setup code from those logs on the HTTPS
dashboard within 30 minutes and choose a unique admin password. Restrict log
access. Restart to renew an expired code before setup.

Check the three areas, run a custom prediction, save a scenario and restart.
Sign back in and confirm the scenario persisted. Enable volume backups before
collecting field records. To roll back, redeploy the last working image with
the same volume. Never delete the volume as part of a redeploy.

This is a historical screening pilot. A hosted prediction is a simulation,
not an emergency flood warning.
