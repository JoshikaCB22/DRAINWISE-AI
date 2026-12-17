"""Screen historical GCC hotspot points for field review without assigning outcomes."""
import argparse
from collections import Counter
from contextlib import closing
import hashlib
from itertools import pairwise
import json
import math
from pathlib import Path
import sqlite3

from features import project, proximity
from pilot import WINDOWS

ARCHIVE = {
    "2015": ("hotspots_gcc_2015.parquet", "7a9c7f2b608ca5cbbcef0186ae8a16946ac935f31560ea65a6126eec5bd2a6ff"),
    "2020": ("hotspots_gcc_nem2020.parquet", "bbdb44158a0920305e2c88f0401379aee425e2829dc0d5a3a42a11db0452f758"),
}


def read_points(folder, year):
    import duckdb
    filename, digest = ARCHIVE[year]
    path = folder / filename
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Unexpected archive revision for {filename}")
    label = "location" if year == "2015" else "name"
    depth = "inundation_ft" if year == "2015" else "NULL"
    return duckdb.read_parquet(str(path)).select(
        f"id, longitude, latitude, {depth}, {label}").order("id").fetchall()


def roads(folder, db, area):
    rows = {r["id"]: r for r in db.execute("SELECT * FROM streets WHERE area=?", (area,))}
    features = json.loads((folder / f"{area}.terrain.geojson").read_bytes())["features"]
    if not rows or len(features) != len(rows) or set(rows) != {f["id"] for f in features}:
        raise ValueError(f"Rebuild the street database for {area}")
    result = []
    for f in features:
        row = rows[f["id"]]
        if f["properties"]["snapshot"] != row["snapshot"]:
            raise ValueError(f"Snapshot mismatch for {area}")
        edges = list(pairwise(map(project, f["geometry"]["coordinates"])))
        missing = (row["channels_missing"] or row["edge_window"] or
                   row["channel_distance_m"] is None or row["relative_m"] is None)
        review = None if missing else row["relative_m"] <= -2 and row["channel_distance_m"] > 250
        result.append((row["id"], edges, review, row["name"]))
    return result


def nearby(point, segments, radius):
    hits = []
    for key, edges, review, name in segments:
        distance, _ = proximity(point, edges)
        if distance is not None and distance <= radius:
            hits.append((distance, key, review, name))
    hits.sort()
    return {"segments": len(hits), "nearest_candidate": hits[0][1] if hits else None,
            "nearest_name": hits[0][3] if hits else None,
            "distance_m": hits[0][0] if hits else None,
            "screenable": sum(flag is not None for _, _, flag, _ in hits),
            "review_at_60mm": sum(flag is True for _, _, flag, _ in hits)}


def audit(archive, folder, radius):
    if not math.isfinite(radius) or radius <= 0:
        raise ValueError("Radius must be finite and positive")
    with closing(sqlite3.connect((folder/"features.sqlite").resolve().as_uri()+"?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        layers = {area: roads(folder, db, area) for area in WINDOWS}
    result = {"scope": "Historical inspection leads only", "radius_m": radius, "sources": {}}
    for year in ARCHIVE:
        points = read_points(archive, year)
        counts = Counter()
        leads = []
        for key, lon, lat, depth, label in points:
            if lon is None or lat is None or not (-180 <= lon <= 180 and -90 <= lat <= 90):
                raise ValueError(f"Invalid coordinates in {year}, record {key}")
            for area, (s, w, n, e) in WINDOWS.items():
                if s <= lat <= n and w <= lon <= e:
                    counts[area] += 1
                    leads.append(dict(source_id=key, archive_name=label, area=area, archive_band=depth,
                                      **nearby(project((lon, lat)), layers[area], radius)))
        result["sources"][year] = dict(rows=len(points), by_area={a: counts[a] for a in WINDOWS},
                                       leads=leads)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--radius", type=float, default=50)
    parser.add_argument("--data", type=Path, default=Path("data"))
    args = parser.parse_args()
    print(json.dumps(audit(args.archive, args.data, args.radius), indent=2))
