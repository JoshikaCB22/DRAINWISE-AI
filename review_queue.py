"""Write one evidence task per report, with the narrowest matches first."""
import csv
import json
from pathlib import Path


def tasks(reports):
    def priority(row):
        count = len(row["candidates"])
        return (0 if count else 1 if row["road"] else 2, count, row["report_date"])

    for row in sorted(reports, key=priority):
        matches = row["candidates"]
        action = ("Verify segment and map date" if matches else
                  "Resolve street name and boundary" if row["road"] else
                  "Find street-level evidence")
        yield [row[key] for key in ("storm", "report_date", "area", "road", "source")] + [
            len(matches), " | ".join(m["id"] + " @ " + m["snapshot"] for m in matches),
            action, "Confirm observation time and independent evidence of flooded or dry conditions"]


def write_queue(reports, stream):
    writer = csv.writer(stream)
    writer.writerow(["Storm", "Publication date", "Area", "Road", "Source", "Candidate count",
                     "Possible segments and map snapshots", "Location check", "Evidence needed"])
    for row in tasks(reports):
        writer.writerow(["'" + v if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@"))
                         else v for v in row])


if __name__ == "__main__":
    data = Path("data")
    reports = json.loads((data / "review.json").read_bytes())
    with (data / "review-tasks.csv").open("w", encoding="utf-8-sig", newline="") as out:
        write_queue(reports, out)
