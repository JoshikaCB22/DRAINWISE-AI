"""Build a local, reproducible street-hour view without assigning flood labels."""
import argparse
import csv
import json
import math
import sqlite3
from contextlib import closing
from datetime import date, datetime, timedelta
from itertools import pairwise
from pathlib import Path

from landcover import sample
from pilot import WINDOWS
from extract_channels import channel_layer, expanded

X = 111195 * math.cos(math.radians(13))
Y = 111195
R = 250


def project(point):
    return (point[0]-80)*X, (point[1]-13)*Y


def midpoint(points):
    lengths = [math.dist(a, b) for a, b in pairwise(points)]
    remaining = sum(lengths)/2
    for (a, b), length in zip(pairwise(points), lengths):
        if length and remaining <= length:
            return tuple(x+(y-x)*remaining/length for x, y in zip(a, b))
        remaining -= length
    raise ValueError("Collapsed road")


def proximity(point, edges):
    """Nearest finite line distance and length clipped to the local disk."""
    nearest, total = math.inf, 0
    for a, b in edges:
        length = math.dist(a, b)
        if not length:
            continue
        dx, dy = (b[0]-a[0])/length, (b[1]-a[1])/length
        x, y = point[0]-a[0], point[1]-a[1]
        along = x*dx+y*dy
        across = abs(x*dy-y*dx)
        nearest = min(nearest, math.hypot(across, max(0, -along, along-length)))
        if across < R:
            half = math.sqrt(R*R-across*across)
            total += max(0, min(length, along+half)-max(0, along-half))
    if math.isinf(nearest):
        return None, None
    return round(nearest, 2), round(total*1000/(math.pi*R*R), 5)


SCHEMA = """
CREATE TABLE channel_sources(area TEXT PRIMARY KEY, snapshot TEXT, source_sha256 TEXT,
 search_bounds TEXT, interior_ways INTEGER);
CREATE TABLE streets(
 id TEXT PRIMARY KEY, area TEXT, snapshot TEXT NOT NULL, osm_way INTEGER, name TEXT,
 lon REAL, lat REAL, length_m REAL, surface_m REAL, relative_m REAL, grade_pct REAL,
 terrain_status TEXT, channel_distance_m REAL, density_km_km2 REAL,
 channels_missing INTEGER, edge_window INTEGER, land_cover TEXT, built_up_pct REAL, water_distance_m REAL, UNIQUE(id,snapshot,area));
CREATE TABLE rainfall(
 area TEXT, end_utc TEXT, end_ist TEXT, model TEXT, grid_lat REAL, grid_lon REAL,
 precip_1h_mm REAL, precip_3h_mm REAL, precip_6h_mm REAL, PRIMARY KEY(area,end_utc));
CREATE TABLE reports(report_id INTEGER PRIMARY KEY, area TEXT, storm TEXT,
 report_date TEXT, road TEXT, source TEXT, status TEXT);
CREATE TABLE review(report_id INTEGER REFERENCES reports, id TEXT, snapshot TEXT, area TEXT,
 FOREIGN KEY(id,snapshot,area) REFERENCES streets(id,snapshot,area),
 PRIMARY KEY(report_id,id));
CREATE TABLE periods(storm TEXT PRIMARY KEY, start_day TEXT, end_day TEXT);
CREATE VIEW street_hour AS SELECT s.*, p.storm, r.end_utc,r.end_ist,r.model,r.grid_lat,r.grid_lon,
 r.precip_1h_mm,r.precip_3h_mm,r.precip_6h_mm,
 s.grade_pct IS NULL AS grade_missing, r.precip_6h_mm IS NULL AS rain_incomplete
 FROM streets s JOIN rainfall r USING(area)
 LEFT JOIN periods p ON substr(r.end_ist,1,10) BETWEEN p.start_day AND p.end_day;
"""


def context(area, point, edges, coverage=None):
    south, west, north, east = WINDOWS[area]
    if coverage:
        if coverage["bounds"] != expanded(area):
            raise ValueError("Unexpected channel search bounds")
        south, west, north, east = coverage["bounds"]
    lon, lat = 80+point[0]/X, 13+point[1]/Y
    boundary = min((lon-west)*X, (east-lon)*X, (lat-south)*Y, (north-lat)*Y)
    dist, density = proximity(point, edges)
    # A peripheral channel provides local evidence only within the search radius.
    if coverage and not coverage["interior_ways"] and dist is not None and dist > R:
        dist, density = None, None
    return lon, lat, dist, density, boundary < R


def streets(folder, area):
    def load(suffix):
        return json.loads((folder/f"{area}{suffix}.geojson").read_bytes())["features"]

    source = {f["id"]: f for f in load("")}
    buffered = channel_layer(folder, area)
    coverage = buffered["channel_context"] if buffered else None
    network = json.loads((folder/f"{area}.drainage.geojson").read_bytes())
    if coverage != network.get("summary",{}).get("channel_context"):
        raise ValueError("Channel source changed. Rebuild drainage layers.")
    if buffered:
        source = {k:v for k,v in source.items() if v["properties"]["kind"]=="road"}
        source.update({f["id"]:f for f in buffered["features"]})
    edges, roads = [], []
    for suffix, kind in [(".drainage", "channel"), (".terrain", "road")]:
        for f in (network["features"] if kind=="channel" else load(suffix)):
            if f["geometry"]["type"] == "Point":
                continue
            original = source.pop(f["id"])
            p = f["properties"]
            if (p["area"] != area or p["kind"] != kind or f["geometry"] != original["geometry"]
                    or any(p[k] != v for k, v in original["properties"].items())):
                raise ValueError(f"Stale {suffix} layer for {area}")
            points = list(map(project, f["geometry"]["coordinates"]))
            if kind == "channel":
                edges.extend(pairwise(points))
            else:
                roads.append((f["id"], p, midpoint(points)))
    if source:
        raise ValueError(f"Incomplete layers for {area}")
    for key, p, point in roads:
        lon, lat, dist, density, at_edge = context(area, point, edges, coverage)
        t = p["terrain"]
        yield (key, area, p["snapshot"], p["osm_way"], p["name"], lon, lat,
               t["length_m"], t["surface_m"], t["relative_m"], t["grade_pct"],
               t["status"], dist, density, dist is None, at_edge, *sample(lon, lat))


def rain_rows(stream):
    times = {area: [] for area in WINDOWS}
    for row in csv.DictReader(stream):
        area = row["area"]
        stamp = datetime.fromisoformat(row["end_utc"])
        local = datetime.fromisoformat(row["end_ist"])
        if (stamp.utcoffset() != timedelta(0) or local.utcoffset() != timedelta(hours=5, minutes=30)
                or stamp != local):
            raise ValueError("Invalid rainfall timestamp")
        times[area].append(stamp)
        amounts = [float(row[k]) if row[k] else None for k in
                   ("precip_1h_mm", "precip_3h_mm", "precip_6h_mm")]
        if any(x is not None and (not math.isfinite(x) or x < 0) for x in amounts):
            raise ValueError("Invalid rainfall")
        yield (area, stamp.isoformat(), local.isoformat(), row["model"],
               float(row["grid_lat"]), float(row["grid_lon"]), *amounts)
    reference = sorted(next(iter(times.values())))
    if (not reference or any(sorted(t) != reference for t in times.values())
            or any(b-a != timedelta(hours=1) for a, b in pairwise(reference))):
        raise ValueError("Missing or duplicate pilot hours")


def import_events(db, folder, manifest):
    periods = {}
    for row in csv.DictReader(manifest):
        storm = row["storm"].strip()
        start, end = (date.fromisoformat(row[k]) for k in ("start", "end"))
        if (not storm or storm in periods or end < start or
                any(start <= b and end >= a for a, b in periods.values())):
            raise ValueError("Invalid, duplicate or overlapping event")
        periods[storm] = start, end
        db.execute("INSERT INTO periods VALUES (?,?,?)", (storm, str(start), str(end)))
        with (folder/f"rain_{start}_{end}.csv").open(newline="", encoding="utf-8") as stream:
            rows = list(rain_rows(stream))
        expected = ((end-start).days+1)*24*len(WINDOWS)
        if len(rows) != expected or any(not start <= date.fromisoformat(r[2][:10]) <= end for r in rows):
            raise ValueError(f"Wrong rainfall coverage for {storm}")
        db.executemany("INSERT INTO rainfall VALUES (?,?,?,?,?,?,?,?,?)", rows)
    if not periods:
        raise ValueError("Empty event manifest")
    return periods


def build(db, folder, rain, events=None):
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript(SCHEMA)
    for area in WINDOWS:
        db.executemany("INSERT INTO streets VALUES (" + ",".join(["?"]*19) + ")",
                       streets(folder, area))
        buffered = channel_layer(folder,area)
        if buffered:
            info = buffered["channel_context"]
            db.execute("INSERT INTO channel_sources VALUES (?,?,?,?,?)",
                       (area,info["snapshot"],info["source_sha256"],json.dumps(info["bounds"]),info["interior_ways"]))
    if events:
        with events.open(newline="", encoding="utf-8") as stream:
            periods = import_events(db, folder, stream)
        from event_store import replay
        replay(db, folder)
    else:
        with rain.open(newline="", encoding="utf-8") as stream:
            db.executemany("INSERT INTO rainfall VALUES (?,?,?,?,?,?,?,?,?)", rain_rows(stream))
    for i, report in enumerate(json.loads((folder/"review.json").read_bytes()), 1):
        if events and report["storm"] not in periods:
            raise ValueError("Report references unknown event")
        db.execute("INSERT INTO reports VALUES (?,?,?,?,?,?,?)",
                   (i, report["area"], report["storm"], report["report_date"],
                    report["road"], report["source"], report["status"]))
        for candidate in report["candidates"]:
            db.execute("INSERT INTO review VALUES (?,?,?,?)",
                       (i, candidate["id"], candidate["snapshot"], report["area"]))
    db.commit()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--events", type=Path)
    mode.add_argument("--rain", type=Path, default=Path("data/rain_2023-12-03_2023-12-07.csv"))
    folder = Path("data")
    tmp = folder/"features.tmp"
    tmp.unlink(missing_ok=True)
    with closing(sqlite3.connect(tmp)) as db:
        args = parser.parse_args()
        build(db, folder, args.rain, args.events)
        for row in db.execute("SELECT area,count(*),sum(channels_missing),sum(edge_window) FROM streets GROUP BY area"):
            print("Area, segments, missing channels, boundary flags:", row)
        print("Street-hours:", db.execute("SELECT count(*) FROM street_hour").fetchone()[0])
    tmp.replace(folder/"features.sqlite")
