"""Rebuild the small GIS layer from hash-checked archive files."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from audit_hotspots import ARCHIVE, read_points
from pilot import WINDOWS


def extract(folder):
    result = {area: [] for area in WINDOWS}
    for year in ARCHIVE:
        for key, lon, lat, band, name in read_points(folder, year):
            if lon is None or lat is None or not (-180 <= lon <= 180 and -90 <= lat <= 90):
                raise ValueError(f"Invalid point {year}/{key}")
            for area, (south, west, north, east) in WINDOWS.items():
                if south <= lat <= north and west <= lon <= east:
                    result[area].append(dict(year=year, id=key, lat=lat, lon=lon,
                                             band=band, name=(name or "").strip()))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    payload = extract(parser.parse_args().archive)
    (ROOT/"ui/hotspots.json").write_text(json.dumps(payload, indent=2, allow_nan=False)+"\n",
                                         encoding="utf-8")
