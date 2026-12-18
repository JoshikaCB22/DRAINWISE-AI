"""Cross-check reviewed road candidates against Sentinel-2 visibility, without labels."""
import csv
import json
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

from visibility import classify


def match_scenes(reports, samples):
    index = defaultdict(dict)
    for sample in samples:
        key = sample["event"], sample["segment"], sample["snapshot"]
        stamp = datetime.fromisoformat(sample["acquired_ist"])
        if stamp.utcoffset() != timedelta(hours=5, minutes=30):
            raise ValueError("Expected acquisition time in IST")
        kind = classify(int(sample["scl"]) if sample["scl"] else None)
        scene = sample["scene"]
        value = stamp.isoformat(), kind
        if index[key].setdefault(scene, value) != value:
            raise ValueError("Conflicting records for one scene and segment")

    for report in reports:
        for candidate in report["candidates"]:
            key = report["storm"], candidate["id"], candidate["snapshot"]
            scenes = index.get(key, {})
            dates = sorted({stamp[:10] for stamp, _ in scenes.values()})
            yield dict(storm=key[0], segment=key[1], snapshot=key[2],
                       publication_date=report["report_date"], source=report["source"],
                       acquisition_dates_ist=" | ".join(dates), scenes=len(scenes),
                       same_publication_date=report["report_date"] in dates,
                       cloud_only=all(k == "cloud" for _, k in scenes.values()) if scenes else None,
                       scene_classes=" | ".join(sorted({k for _, k in scenes.values()})))


if __name__ == "__main__":
    data = Path("data")
    reports = json.loads((data / "review.json").read_bytes())
    with (data / "visibility.csv").open(newline="", encoding="utf-8-sig") as stream:
        rows = list(match_scenes(reports, csv.DictReader(stream)))
    if not rows:
        raise SystemExit("No candidate segments to check")
    with (data / "scene-matches.csv").open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print("Report-segment pairs", len(rows), "cloud only", sum(r["cloud_only"] is True for r in rows),
          "missing", sum(not r["scenes"] for r in rows),
          "same publication day", sum(r["same_publication_date"] for r in rows))
