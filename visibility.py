"""Audit scene classes at segment midpoints. Never infer a flood label."""
import csv
import json
import re
import sqlite3
import subprocess
from collections import Counter
from contextlib import closing
from pathlib import Path
from urllib.request import urlopen


def classify(value):
    if value == 6:
        return "water_review"
    if value in (4, 5):
        return "land_review"
    if value in (8, 9, 10):
        return "cloud"
    if value in (0, 1, 2, 3, 7, 11, None):
        return "other_unknown"
    raise ValueError("Unexpected SCL code")


def sample(path, streets):
    points = "".join(f"{lon} {lat}\n" for _, _, lon, lat in streets)
    output = subprocess.run(["gdallocationinfo", "-wgs84", "-valonly", str(path)],
                            input=points, text=True, capture_output=True, check=True)
    values = output.stdout.splitlines()
    if len(values) != len(streets):
        raise ValueError("GDAL returned an incomplete sample")
    return [int(v) if v.strip() else None for v in values]


def main():
    folder = Path("data")
    cache = folder/"scl"
    cache.mkdir(exist_ok=True)
    with closing(sqlite3.connect("file:data/features.sqlite?mode=ro", uri=True)) as db:
        streets = db.execute("SELECT id,snapshot,lon,lat FROM streets ORDER BY id").fetchall()
    events = json.loads((folder/"scenes.json").read_bytes())
    tmp = folder/"visibility.tmp"
    with tmp.open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["event", "scene", "acquired_ist", "segment", "snapshot", "scl", "review"])
        for event in events:
            for item in event["scenes"]:
                if item["collection"] != "sentinel-2-l2a":
                    continue
                name, url = item["scene"], item["scl"]
                if not re.fullmatch(r"[A-Za-z0-9_-]+", name) or not url or not url.startswith(
                        "https://sentinel-cogs.s3.us-west-2.amazonaws.com/"):
                    raise ValueError("Check optical asset source")
                path = cache/(name+".tif")
                if not path.exists():
                    with urlopen(url, timeout=120) as response:
                        raw = response.read()
                    path.write_bytes(raw)
                values = sample(path, streets)
                print(name, Counter(map(classify, values)))
                for (key, snapshot, _, _), value in zip(streets, values):
                    writer.writerow([event["storm"], name, item["acquired_ist"], key,
                                     snapshot, value, classify(value)])
    tmp.replace(folder/"visibility.csv")


if __name__ == "__main__":
    main()
