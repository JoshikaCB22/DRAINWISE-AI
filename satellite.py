"""Inventory candidate imagery. Scene footprints do not establish inundation."""
import csv
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

from pilot import WINDOWS

IST = timezone(timedelta(hours=5, minutes=30))
CATALOG = "https://earth-search.aws.element84.com/v1/search"
COLLECTIONS = ("sentinel-1-grd", "sentinel-2-l2a")


def interval(event):
    a, b = [datetime.strptime(event[k], "%Y-%m-%d").replace(tzinfo=IST)
            for k in ("start", "end")]
    if b < a:
        raise ValueError("Reversed event")
    return a, b + timedelta(days=1)


def query(event):
    south, west, north, east = zip(*WINDOWS.values())
    bbox = [min(west), min(south), max(east), max(north)]
    times = [t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
             for t in interval(event)]
    return CATALOG + "?" + urlencode(dict(collections=",".join(COLLECTIONS),
        bbox=",".join(map(str, bbox)), datetime="/".join(times), limit=100), safe=",:/")


def inventory(event, result):
    start, stop = interval(event)
    items = result["features"]
    if (result.get("numberMatched", len(items)) != len(items)
            or ("numberMatched" not in result and any(link["rel"] == "next" for link in result["links"]))):
        raise ValueError("Incomplete catalog page. Split event into shorter periods.")
    scenes = {}
    for item in items:
        p = item["properties"]
        stamp = datetime.fromisoformat(p["datetime"].replace("Z", "+00:00"))
        if stamp.tzinfo is None or item["collection"] not in COLLECTIONS:
            raise ValueError("Invalid scene time or collection")
        if start <= stamp < stop:
            key = (item["collection"], item["id"])
            scenes[key] = dict(collection=key[0], scene=key[1],
                acquired_ist=stamp.astimezone(IST).isoformat(),
                scl=item.get("assets", {}).get("scl", {}).get("href"),
                scene_cloud_pct=p.get("eo:cloud_cover"), bbox=item["bbox"],
                source=next(link["href"] for link in item["links"] if link["rel"] == "self"))
    return dict(**event, query=query(event), scenes=list(scenes.values()))


def fetch(event):
    with urlopen(query(event), timeout=90) as response:
        return inventory(event, json.load(response))


if __name__ == "__main__":
    with open("events.csv", newline="") as stream, ThreadPoolExecutor(2) as pool:
        results = list(pool.map(fetch, csv.DictReader(stream)))
    folder = Path("data")
    folder.mkdir(exist_ok=True)
    (folder/"scenes.json").write_text(json.dumps(results, indent=2))
    for event in results:
        print(event["storm"], {c: sum(s["collection"] == c for s in event["scenes"])
                               for c in COLLECTIONS})
