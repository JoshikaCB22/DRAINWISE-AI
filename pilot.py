"""Convert Overpass JSON to a reviewable segment layer."""
import argparse
import json
import math
from collections import Counter
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

# Approximate discovery windows, not administrative boundaries.
WINDOWS = {
    "Velachery": (12.966, 80.210, 12.989, 80.235),
    "Pallikaranai": (12.922, 80.198, 12.948, 80.227),
    "Madipakkam": (12.949, 80.184, 12.969, 80.209),
}


def query(area):
    box = ",".join(map(str, WINDOWS[area]))
    return f'''[out:json][timeout:90];
    (way["highway"~"^(primary|secondary|tertiary|residential|service|unclassified|living_street)$"]({box});
     way["waterway"~"^(drain|ditch|canal)$"]({box}););
    out body geom;'''


def convert(raw, area):
    if raw.get("remark") or not raw.get("elements"):
        raise ValueError(raw.get("remark") or "Empty extract")
    ways = [w for w in raw["elements"] if w["type"] == "way"]
    counts = Counter(n for w in ways for n in w["nodes"])
    features = []
    ids = set()
    for w in ways:
        nodes = w["nodes"]
        coords = [[p["lon"], p["lat"]] for p in w["geometry"]]
        if len(nodes) != len(coords) or len(nodes) < 2:
            raise ValueError("Incomplete geometry")
        for x, y in coords:
            if not (math.isfinite(x) and math.isfinite(y) and 79 < x < 81 and 12 < y < 14):
                raise ValueError("Check longitude and latitude")
        tags = w["tags"]
        kind = "channel" if "waterway" in tags else "road"
        start = 0
        for i in range(1, len(nodes)):
            if counts[nodes[i]] == 1 and i != len(nodes)-1:
                continue
            key = f"{area}/{w['id']}/{start}"
            line = coords[start:i+1]
            if key in ids or len(set(map(tuple, line))) < 2:
                raise ValueError("Duplicate ID or collapsed segment")
            ids.add(key)
            props = dict(area=area, kind=kind, name=tags.get("name"),
                         osm_way=w["id"], first_node=nodes[start], last_node=nodes[i],
                         evidence="mapped", snapshot=raw.get("osm3s", {}).get("timestamp_osm_base"))
            features.append(dict(type="Feature", id=key, properties=props,
                                 geometry=dict(type="LineString", coordinates=line)))
            start = i
    if not features:
        raise ValueError("No ways")
    return dict(type="FeatureCollection", features=features)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("area", choices=WINDOWS)
    parser.add_argument("--input", type=Path)
    args = parser.parse_args()
    folder = Path("data")
    folder.mkdir(exist_ok=True)
    if args.input:
        source = args.input.read_bytes()
    else:
        req = Request("https://overpass-api.de/api/interpreter",
                      data=urlencode({"data": query(args.area)}).encode(),
                      headers={"User-Agent": "DrainwiseAI/0.1 (Chennai student pilot)"})
        with urlopen(req, timeout=120) as response:
            source = response.read()
    result = convert(json.loads(source), args.area)
    (folder / (args.area + ".json")).write_bytes(source)
    (folder / (args.area + ".geojson")).write_text(json.dumps(result))
    print(args.area, Counter(f["properties"]["kind"] for f in result["features"]))
