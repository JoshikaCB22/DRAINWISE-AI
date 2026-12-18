"""Read-only screening of normalized external street observations."""
import argparse
import csv
import json
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from urllib.parse import urlsplit

from ml import FIELDS

HEADER = ["city", "storm", *FIELDS]


def audit(stream):
    reader = csv.DictReader(stream)
    if reader.fieldnames != HEADER:
        raise ValueError("Use the external-template.csv header")
    issues = []
    groups = defaultdict(list)
    cities = defaultdict(Counter)
    storms = defaultdict(set)
    for row in reader:
        line = reader.line_num
        if None in row or any(not (v or "").strip() for v in row.values()):
            issues.append([line, "missing or extra fields"])
            continue
        r = {k: v.strip() for k, v in row.items()}
        city = r["city"].casefold()
        if city in {"chennai", "madras"}:
            issues.append([line, "use the Chennai observation workflow"])
            continue
        try:
            stamp = datetime.fromisoformat(r["observed_utc"])
            source = urlsplit(r["source_url"])
            if stamp.utcoffset() != timedelta(0) or stamp.minute or stamp.second or stamp.microsecond:
                raise ValueError
            if source.scheme != "https" or not source.hostname:
                raise ValueError
        except ValueError:
            issues.append([line, "check exact UTC hour and HTTPS evidence URL"])
            continue
        if (r["outcome"] not in ("flooded", "dry") or r["geometry_checked"] != "yes"
                or r["reviewer"].casefold() == r["independent_verifier"].casefold()):
            issues.append([line, "check outcome, geometry and independent review"])
            continue
        groups[city, r["segment_id"], stamp].append((line, r))
    for (city, _, _), records in groups.items():
        if len(records) > 1:
            issues.extend([line, "duplicate or conflicting street-hour"] for line, _ in records)
            continue
        _, row = records[0]
        cities[city][row["outcome"]] += 1
        storms[city].add(row["storm"].casefold())
    return {"scope": "Metadata only. No labels imported.", "issues": sorted(issues),
            "cities": {city: {"dry": counts["dry"], "flooded": counts["flooded"],
                              "storms": len(storms[city]), "both_classes": len(counts) == 2}
                       for city, counts in cities.items()}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path")
    with open(parser.parse_args().csv_path, encoding="utf-8-sig", newline="") as stream:
        print(json.dumps(audit(stream), indent=2))
