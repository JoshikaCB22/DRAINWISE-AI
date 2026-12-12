"""Build a review queue from news reports, never automatic training labels."""
import csv
import json
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

from pilot import WINDOWS


def normalize(name):
    return " ".join((name or "").casefold().split())


def review(rows, folder):
    seen = set()
    results = []
    for row in rows:
        area = row["area"]
        road = normalize(row["road"])
        date.fromisoformat(row["report_date"])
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
    with open("reports.csv", encoding="utf-8", newline="") as stream:
        reports = review(csv.DictReader(stream), data)
    (data / "review.json").write_text(json.dumps(reports, indent=2))
    for report in reports:
        print(report["area"], report["status"], len(report["candidates"]))
