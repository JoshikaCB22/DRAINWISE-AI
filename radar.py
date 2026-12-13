"""Compare Sentinel-1 product footprints and timing. No image classification."""
import csv
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

from satellite import CATALOG, IST, WINDOWS, interval

SOURCES = {"sentinel-1-grd": CATALOG,
           "sentinel-1-rtc": "https://planetarycomputer.microsoft.com/api/stac/v1/search"}


def bounds(event):
    start, stop = interval(event)
    return start - timedelta(days=24), stop + timedelta(days=12)


def search_url(event, collection):
    south, west, north, east = zip(*WINDOWS.values())
    times = [t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") for t in bounds(event)]
    return SOURCES[collection] + "?" + urlencode(dict(collections=collection,
        bbox=",".join(map(str, (min(west), min(south), max(east), max(north)))),
        datetime="/".join(times), limit=100), safe=",:/")


def phase(event, stamp):
    if stamp.tzinfo is None:
        raise ValueError("Missing acquisition timezone")
    start, stop = interval(event)
    left, right = bounds(event)
    if not left <= stamp < right:
        return None
    return "before" if stamp < start else "after" if stamp >= stop else "during"


def coverage(geometry):
    from shapely.geometry import box, shape
    polygon = shape(geometry)
    if polygon.is_empty or not polygon.is_valid or polygon.geom_type not in ("Polygon","MultiPolygon"):
        raise ValueError("Bad radar footprint")
    result = {}
    for area, (s,w,n,e) in WINDOWS.items():
        window = box(w,s,e,n)
        result[area] = ("full" if polygon.covers(window) else
                        "partial" if polygon.intersection(window).area > 0 else "none")
    return result


def audit(event, collection, payload):
    items = payload["features"]
    total = payload.get("numberMatched")
    if ((total is not None and len(items) != total) or
            (total is None and any(x["rel"] == "next" for x in payload["links"]))):
        raise ValueError("Incomplete radar search")
    rows = {}
    for item in items:
        if item["collection"] != collection:
            raise ValueError("Wrong radar collection")
        props = item["properties"]
        stamp = datetime.fromisoformat(props["datetime"].replace("Z","+00:00"))
        timing = phase(event, stamp)
        if timing:
            rows[item["id"]] = dict(storm=event["storm"], phase=timing,
                time_ist=stamp.astimezone(IST).isoformat(), collection=collection,
                orbit=props["sat:relative_orbit"], direction=props["sat:orbit_state"],
                **coverage(item["geometry"]),
                source=next(x["href"] for x in item["links"] if x["rel"] == "self"))
    return sorted(rows.values(), key=lambda row: (row["time_ist"],row["source"]))


def fetch(job):
    event, collection = job
    with urlopen(search_url(event, collection), timeout=90) as response:
        return audit(event, collection, json.load(response))


def write(groups, path):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, lineterminator="\n", fieldnames=["storm","phase","time_ist","collection",
                                "orbit","direction",*WINDOWS,"source"])
        writer.writeheader()
        for rows in groups:
            writer.writerows(rows)


if __name__ == "__main__":
    with open("events.csv", newline="") as stream:
        jobs = [(event,c) for event in csv.DictReader(stream) for c in SOURCES]
    with ThreadPoolExecutor(4) as pool:
        groups = list(pool.map(fetch, jobs))
    folder = Path("data")
    folder.mkdir(exist_ok=True)
    write(groups, folder/"radar.csv")
    for (event, collection), rows in zip(jobs, groups):
        print(event["storm"], collection, len(rows), "products,",
              sum(r["phase"] == "during" for r in rows), "during")
