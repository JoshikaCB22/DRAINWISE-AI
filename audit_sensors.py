"""Offline archive screening. Raw source dates only, no feature imports."""
import argparse
import csv
import json
from pathlib import Path

from pilot import WINDOWS

# Only compare identifiers within their intended networks.
NETWORKS = [
    ("arg_registry_328", "stationid", "aws_arg_rain_met", "awsid", "rainfall"),
    ("aws_registry_39", "awsid", "aws_arg_rain_met", "awsid", "rainfall"),
    ("srg", "station_name", "srg_rain", "srgid", "rainfall"),
    ("awlr_44", "awlrid", "awlr_waterlevel", "awlrid", "coalesce(waterlevel, water_level)"),
]


def locate(lat, lon):
    if lat is None or lon is None:
        return []
    return [area for area, (s, w, n, e) in WINDOWS.items()
            if s <= float(lat) <= n and w <= float(lon) <= e]


def coverage(days, events):
    return {event["storm"]: sum(count for day, count in days.items()
                                if event["start"] <= day <= event["end"])
            for event in events}


def audit(root, events):
    import duckdb
    output = []
    for registry, key, table, field, value in NETWORKS:
        stations = duckdb.read_parquet(str(root/"stations"/(registry+".parquet")))
        readings = duckdb.read_parquet(str(root/"data"/(table+".parquet")))
        targets = [(name, area) for name, lat, lon in
                   stations.select(key, "latitude", "longitude").fetchall()
                   for area in locate(lat, lon)]
        if registry == "aws_registry_39":
            targets.append(("Meenambakkam ISRO", "regional comparison"))
        if not targets:
            continue
        daily = {}
        for name, day, count in readings.aggregate(
                f"{field}, substr(date,1,10), count({value})").fetchall():
            if day:
                daily.setdefault(name, {})[day] = count
        for name, area in targets:
            days = daily.get(name, {})
            output.append(dict(registry=registry, station=name, area=area,
                               dated_values=sum(days.values()), events=coverage(days, events)))
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    with Path(__file__).with_name("events.csv").open(newline="") as stream:
        print(json.dumps(audit(args.archive, list(csv.DictReader(stream))), indent=2))
