"""Hourly ERA5 precipitation for the three pilot windows."""
import argparse
import csv
import json
import math
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

from pilot import WINDOWS

IST = timezone(timedelta(hours=5, minutes=30))
HOUR = timedelta(hours=1)
POINTS = {area: (round((s+n)/2, 5), round((w+e)/2, 5))
          for area, (s, w, n, e) in WINDOWS.items()}


def endpoint(start, end):
    lat, lon = zip(*POINTS.values())
    return "https://archive-api.open-meteo.com/v1/archive?" + urlencode(dict(
        latitude=",".join(map(str, lat)), longitude=",".join(map(str, lon)),
        start_date=start-timedelta(days=1), end_date=end,
        hourly="precipitation", models="era5", timezone="GMT"), safe=",")


def totals(values):
    history = []
    for value in values:
        if value is not None and (type(value) not in (int, float)
                                  or not math.isfinite(value) or value < 0):
            raise ValueError("Invalid precipitation")
        history = (history + [value])[-6:]
        yield {f"precip_{n}h_mm": round(math.fsum(history[-n:]), 4)
               if len(history) >= n and None not in history[-n:] else None
               for n in (1, 3, 6)}


def process(payload, start, end):
    origin = datetime.combine(start-timedelta(days=1), datetime.min.time(), timezone.utc)
    expected = [(origin+i*HOUR).strftime("%Y-%m-%dT%H:%M")
                for i in range(24*((end-start).days+2))]
    if len(payload) != len(POINTS):
        raise ValueError("Incomplete pilot response")
    for idx, ((area, (lat, lon)), block) in enumerate(zip(POINTS.items(), payload)):
        hours = block["hourly"]
        if (block.get("location_id", idx) != idx or block["utc_offset_seconds"] != 0
                or block["hourly_units"]["precipitation"] != "mm"
                or hours["time"] != expected or len(hours["precipitation"]) != len(expected)
                or not abs(block["latitude"]-lat) < .3 or not abs(block["longitude"]-lon) < .3):
            raise ValueError(f"Unexpected grid, units or timestamps for {area}")
        for i, amounts in enumerate(totals(hours["precipitation"])):
            stamp = origin+i*HOUR
            local = stamp.astimezone(IST)
            if start <= local.date() <= end:
                yield dict(area=area, end_utc=stamp.isoformat(), end_ist=local.isoformat(),
                           model="ERA5", grid_lat=block["latitude"], grid_lon=block["longitude"],
                           **amounts)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", type=date.fromisoformat, default=date(2023, 12, 3))
    parser.add_argument("--end", type=date.fromisoformat, default=date(2023, 12, 7))
    parser.add_argument("--input", type=Path, help="Replay saved JSON including request URL")
    args = parser.parse_args()
    if args.end < args.start:
        parser.error("End date precedes start")
    url = endpoint(args.start, args.end)
    if args.input:
        archive = json.loads(args.input.read_bytes())
        if archive["url"] != url:
            parser.error("Archive does not match requested dates or locations")
    else:
        with urlopen(url, timeout=120) as response:
            archive = dict(url=url, downloaded=datetime.now(timezone.utc).isoformat(),
                           payload=json.load(response))
    rows = list(process(archive["payload"], args.start, args.end))
    folder = Path("data")
    folder.mkdir(exist_ok=True)
    stem = folder / f"rain_{args.start}_{args.end}"
    stem.with_suffix(".json").write_text(json.dumps(archive))
    with stem.with_suffix(".csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    for area in POINTS:
        subset = [r for r in rows if r["area"] == area]
        print(area, len(subset), "hours,", sum(r["precip_6h_mm"] is None for r in subset),
              "incomplete 6h windows")


if __name__ == "__main__":
    main()
