"""Prepare missing pilot inputs and launch the local React dashboard."""
import csv
import hashlib
import sqlite3
from contextlib import closing
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from pilot import WINDOWS
from extract_channels import channel_layer, source_path


def prepare():
    npm = shutil.which("npm")
    if not npm:
        raise SystemExit("Install Node.js and npm first.")
    if not Path("node_modules/esbuild").exists():
        subprocess.run([npm, "ci"], check=True)
    subprocess.run([npm, "run", "build"], check=True)
    prepare_data()
    if needs_refresh():
        prepare_features()


def fingerprint(root=Path(".")):
    """Include upstream layers, build logic and the derived review queue."""
    data = root/"data"
    inputs = [root/name for name in (
        "events.csv", "reports.csv", "cover.bin", "features.py", "history.py",
        "landcover.py", "extract_channels.py", "rainfall.py", "event_store.py", "pilot.py")]
    inputs.extend([source_path(data), data/"review.json", data/"event_archive.sqlite"])
    for area in WINDOWS:
        inputs.extend(data/f"{area}{suffix}.geojson" for suffix in ("", ".terrain", ".drainage"))
    with (root/"events.csv").open(newline="", encoding="utf-8") as stream:
        for event in csv.DictReader(stream):
            inputs.append(data/f"rain_{event['start']}_{event['end']}.csv")
    digest = hashlib.sha256(b"drainwise-feature-schema-v1")
    for path in inputs:
        digest.update(path.name.encode()+b"\0")
        if not path.exists():
            digest.update(b"missing")
            continue
        with path.open("rb") as stream:
            content = hashlib.sha256()
            for chunk in iter(lambda: stream.read(262144), b""):
                content.update(chunk)
            digest.update(content.digest())
    return digest.hexdigest()


def needs_refresh(root=Path(".")):
    path = root/"data/features.sqlite"
    if not path.is_file():
        return True
    with closing(sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='build_info'").fetchone():
            return True
        return db.execute("SELECT fingerprint FROM build_info").fetchone() != (fingerprint(root),)


def prepare_features():
    subprocess.run([sys.executable, "history.py"], check=True)
    expected = fingerprint()
    subprocess.run([sys.executable, "features.py", "--events", "events.csv"], check=True)
    if fingerprint() != expected:
        raise RuntimeError("Pilot inputs changed during rebuild. Restart to refresh features.")
    with closing(sqlite3.connect("file:data/features.sqlite?mode=rw",uri=True)) as db, db:
        db.execute("CREATE TABLE build_info(fingerprint TEXT NOT NULL)")
        db.execute("INSERT INTO build_info VALUES (?)", (expected,))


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
