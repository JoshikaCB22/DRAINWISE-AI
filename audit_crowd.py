"""Count candidate records only. Never assign labels or write to the pilot."""
import argparse
import csv
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re

from pilot import WINDOWS

IST = timezone(timedelta(hours=5, minutes=30))


def audit(rows, events):
    periods = {e["storm"]: (e["start"], e["end"]) for e in events}
    results = {"rows": 0, "invalid": 0, "in_any_pilot": 0, "both": 0,
               "by_event": {s: {"all_locations": 0, **dict.fromkeys(WINDOWS, 0)}
                            for s in periods}}
    for stamp, point in rows:
        results["rows"] += 1
        match = re.fullmatch(r"POINT\s*\(\s*([^\s]+)\s+([^\s]+)\s*\)", point or "")
        try:
            if not match or not isinstance(stamp, datetime) or stamp.utcoffset() is None:
                raise ValueError
            lon, lat = map(float, match.groups())
            if not (-180 <= lon <= 180 and -90 <= lat <= 90):
                raise ValueError
        except ValueError:
            results["invalid"] += 1
            continue
        day = stamp.astimezone(IST).date().isoformat()
        areas = [name for name, (south, west, north, east) in WINDOWS.items()
                 if south <= lat <= north and west <= lon <= east]
        results["in_any_pilot"] += bool(areas)
        matched = False
        for storm, (start, end) in periods.items():
            if start <= day <= end:
                counts = results["by_event"][storm]
                counts["all_locations"] += 1
                for area in areas:
                    counts[area] += 1
                matched = True
        results["both"] += matched and bool(areas)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parquet", type=Path)
    args = parser.parse_args()
    if not args.parquet.is_file():
        parser.error("Provide a local reports_scrubbed.parquet file")
    import duckdb
    rows = duckdb.read_parquet(str(args.parquet)).select("imagetimestamp, pointgeom")
    with Path(__file__).with_name("events.csv").open(newline="") as stream:
        print(json.dumps(audit(rows.fetchall(), csv.DictReader(stream)), indent=2))
