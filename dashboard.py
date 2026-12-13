"""Prepare missing pilot inputs and launch the local React dashboard."""
import csv
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from pilot import WINDOWS
from extract_channels import channel_layer


def prepare():
    npm = shutil.which("npm")
    if not npm:
        raise SystemExit("Install Node.js and npm first.")
    if not Path("node_modules/esbuild").exists():
        subprocess.run([npm, "ci"], check=True)
    subprocess.run([npm, "run", "build"], check=True)
    prepare_data()
    db = Path("data/features.sqlite")
    if not db.exists() or any(p.stat().st_mtime > db.stat().st_mtime for p in Path("data").glob("*.drainage.geojson")):
        prepare_features()


def prepare_features():
    subprocess.run([sys.executable, "history.py"], check=True)
    subprocess.run([sys.executable, "features.py", "--events", "events.csv"], check=True)


def prepare_data():
    data = Path("data")
    missing = [area for area in WINDOWS if not (data/f"{area}.geojson").exists()]
    for area in missing:
        subprocess.run([sys.executable, "pilot.py", area], check=True)
    for stage in ("terrain", "drainage"):
        def stale(area):
            derived = data/f"{area}.{stage}.geojson"
            if stage=="drainage" and derived.exists():
                expected = (channel_layer(data,area) or {}).get("channel_context")
                if json.loads(derived.read_bytes())["summary"].get("channel_context") != expected:
                    return True
            return not derived.exists() or derived.stat().st_mtime < (data/f"{area}.geojson").stat().st_mtime
        if missing or any(stale(a) for a in WINDOWS):
            subprocess.run([sys.executable, f"{stage}.py"], check=True)
    with open("events.csv", newline="") as stream:
        for event in csv.DictReader(stream):
            start, end = event["start"], event["end"]
            if not (data/f"rain_{start}_{end}.csv").exists():
                subprocess.run([sys.executable, "rainfall.py", "--start", start, "--end", end],
                               check=True)


if __name__ == "__main__":
    import uvicorn
    os.chdir(Path(__file__).resolve().parent)
    from accounts import setup
    setup()
    prepare()
    uvicorn.run("api:app", host="127.0.0.1", port=8000)
