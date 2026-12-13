"""Build a review queue from news reports, never automatic training labels."""
import csv
import json
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

from pilot import WINDOWS


def normalize(name):
    return " ".join((name or "").casefold().split())


def validate_period(row, periods):
    window = periods.get(row["storm"])
    if window is None:
        raise ValueError("Report references unknown event")
    if not window[0] <= date.fromisoformat(row["report_date"]) <= window[1]:
        raise ValueError("Publication date outside event window")


def review(rows, folder, periods=None):
    seen = set()
    results = []
    for row in rows:
        area = row["area"]
        road = normalize(row["road"])
        if periods is None:
            date.fromisoformat(row["report_date"])
        else:
            validate_period(row, periods)
        url = urlsplit(row["source"])
        if area not in WINDOWS or not row["storm"].strip() or url.scheme != "https" or not url.hostname:
            raise ValueError("Invalid pilot area, event or source")
        key = (row["storm"], area, road, row["source"], row["report_date"])
        if key in seen:
            raise ValueError("Duplicate report")
        seen.add(key)
        matches = []
        status = "area_only"
        if road:
            layer = json.loads((folder / f"{area}.geojson").read_text())
            for feature in layer["features"]:
                props = feature["properties"]
                if props["area"] != area:
                    raise ValueError("Wrong study window")
                if props["kind"] == "road" and normalize(props["name"]) == road:
                    matches.append(dict(id=feature["id"], snapshot=props["snapshot"]))
            status = "needs_review" if matches else "unmatched"
        results.append(dict(row, status=status, candidates=matches))
    return results


if __name__ == "__main__":
    data = Path("data")
    with open("events.csv", newline="", encoding="utf-8") as stream:
        periods = {r["storm"]: (date.fromisoformat(r["start"]), date.fromisoformat(r["end"]))
                   for r in csv.DictReader(stream)}
    with open("reports.csv", encoding="utf-8", newline="") as stream:
        reports = review(csv.DictReader(stream), data, periods)
    (data / "review.json").write_text(json.dumps(reports, indent=2))
    for report in reports:
        print(report["area"], report["status"], len(report["candidates"]))
