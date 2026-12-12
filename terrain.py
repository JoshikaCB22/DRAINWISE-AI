"""Surface screening for Chennai pilot roads using a pinned GLO-30 tile."""
import hashlib
import json
import math
from pathlib import Path
from statistics import median
from urllib.request import urlopen

from pilot import WINDOWS

TILE = "Copernicus_DSM_COG_10_N12_00_E080_00_DEM"
URL = f"https://copernicus-dem-30m.s3.amazonaws.com/{TILE}/{TILE}.tif"
SHA = "1a01ef3e05aa76aa4d47908cf2d29d300859b6b1777bf8a9222ac052f9bd3111"


def load_tile(path):
    from PIL import Image
    if not path.exists():
        with urlopen(URL, timeout=150) as stream:
            raw = stream.read()
        if hashlib.sha256(raw).hexdigest() != SHA:
            raise ValueError("Unexpected download. Verify tile release before updating checksum.")
        path.write_bytes(raw)
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA:
        raise ValueError("Wrong or corrupted N12E080 tile")
    with Image.open(path) as image:
        return image.copy()


def cell(lon, lat):
    # Pixel centres for the fixed point-registered N12E080 tile.
    return math.floor((lon-80)*3600+.5), math.floor((13-lat)*3600+.5)


def profile(coords):
    points = []
    length = 0
    for (x, y), (u, v) in zip(coords, coords[1:]):
        distance = 111195 * math.hypot((u-x)*math.cos(math.radians((y+v)/2)), v-y)
        length += distance
        steps = max(1, math.ceil(distance/15))
        for i in range(steps):
            points.append(cell(x+(u-x)*i/steps, y+(v-y)*i/steps))
    if not length:
        raise ValueError("Zero length road")
    return length, points + [cell(*coords[-1])]


def metrics(coords, read):
    length, path = profile(coords)
    heights = {p: read(p) for p in dict.fromkeys(path)}
    result = dict(length_m=round(length, 2), cells=len(heights), surface_m=None,
                  min_surface_m=None, grade_pct=None, relative_m=None,
                  low_candidate=None, status="missing_surface")
    if None in heights.values():
        return result
    result.update(surface_m=round(median(heights.values()), 2),
                  min_surface_m=round(min(heights.values()), 2), status="limited_grade")
    if length >= 60 and len(heights) >= 3 and path[0] != path[-1]:
        grade = 100*abs(heights[path[-1]]-heights[path[0]])/length
        result.update(grade_pct=round(grade, 3), status="sampled")
    contrasts = []
    for (x, y), height in heights.items():
        ring = [read((x+dx, y+dy)) for dx, dy in
                [(5, 0), (-5, 0), (0, 5), (0, -5), (4, 3), (-4, 3), (4, -3), (-4, -3)]]
        if None not in ring:
            contrasts.append(height-median(ring))
    if len(contrasts) == len(heights):
        result["relative_m"] = round(median(contrasts), 2)
        result["low_candidate"] = result["relative_m"] <= -2
    return result


def main():
    folder = Path("data")
    folder.mkdir(exist_ok=True)
    tile = load_tile(folder / "N12E080.tif")

    def read(p):
        x, y = p
        if 0 <= x < tile.width and 0 <= y < tile.height:
            height = tile.getpixel(p)
            if math.isfinite(height) and height != -32768:
                return height
        return None

    for area in WINDOWS:
        layer = json.loads((folder / f"{area}.geojson").read_bytes())
        roads = [f for f in layer["features"] if f["properties"]["kind"] == "road"]
        for road in roads:
            road["properties"]["terrain"] = metrics(road["geometry"]["coordinates"], read)
        rows = [f["properties"]["terrain"] for f in roads]
        output = dict(type="FeatureCollection", features=roads, source=URL, sha256=SHA,
                      attribution="OSM contributors (ODbL), modified Copernicus DEM GLO-30")
        (folder / f"{area}.terrain.geojson").write_text(json.dumps(output, allow_nan=False))
        print(area, len(rows), "roads,", sum(r["surface_m"] is not None for r in rows),
              "heights,", sum(r["grade_pct"] is not None for r in rows), "grades,",
              sum(r["low_candidate"] is True for r in rows), "relative lows")


if __name__ == "__main__":
    main()
