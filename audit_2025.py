"""Compare Chennai archive dates without inferring a common measurement hour."""
import argparse
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path

IST = timezone(timedelta(hours=5, minutes=30))
GAUGES = ("CHNZ13SRG03", "CHNZ15SRG11")
SITES = ("Zone_14_Veerangal_Odai_Near_Puzhuthivakkam_MRTS",
         "Zone_14_Narayanapuram_Lake")


def summarize(rain, water):
    days = defaultdict(lambda: {"rain": defaultdict(list), "source": Counter(),
                                "combined_ist": Counter(), "day_offsets": Counter()})
    for gauge, raw, value in rain:
        if raw and raw.startswith("2025-") and value is not None:
            days[raw[:10]]["rain"][gauge].append(value)
    for site, raw, stamp in water:
        source = raw[:10] if raw else None
        local = None
        if stamp:
            instant = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
            if instant.utcoffset() is None:
                raise ValueError("Timestamp without UTC offset")
            local = instant.astimezone(IST).date().isoformat()
        if source and source.startswith("2025-"):
            days[source]["source"][site] += 1
            if local:
                offset = (date.fromisoformat(local) - date.fromisoformat(source)).days
                days[source]["day_offsets"][offset] += 1
        if local and local.startswith("2025-"):
            days[local]["combined_ist"][site] += 1
    return dict(sorted(days.items()))


def scan(root):
    import duckdb
    rain = duckdb.read_parquet(str(root/"data/srg_rain.parquet"))
    water = duckdb.read_parquet(str(root/"data/awlr_waterlevel.parquet"))
    return summarize(
        rain.filter(f"srgid IN {GAUGES}").select("srgid, date, rainfall").fetchall(),
        water.filter(f"awlrid IN {SITES} AND coalesce(waterlevel, water_level) IS NOT NULL")
             .select("awlrid, date, combined_datetime").fetchall())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    print(json.dumps(scan(args.archive), indent=2))
