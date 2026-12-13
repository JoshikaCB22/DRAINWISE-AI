"""Read-only feature coverage and retrospective split audit. No model training."""
from contextlib import closing
from pathlib import Path
import json
import sqlite3

from ml import examples, split


def audit(folder):
    uri = (folder/"features.sqlite").resolve().as_uri()+"?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        if (db.execute("PRAGMA integrity_check").fetchone()[0] != "ok"
                or db.execute("PRAGMA foreign_key_check").fetchone()):
            raise ValueError("Feature database failed integrity checks")
        areas = [dict(r) for r in db.execute("""
          WITH coverage AS (
            SELECT *, relative_m IS NOT NULL AND channel_distance_m IS NOT NULL
                     AND edge_window=0 AND channels_missing=0 AS usable FROM streets
          )
          SELECT area, count(*) AS segments, count(grade_pct) AS grades,
                 sum(usable) AS screenable, sum(channels_missing) AS missing_channels,
                 sum(edge_window) AS boundary,
                 CASE WHEN sum(usable)>0 THEN
                   sum(CASE WHEN usable AND relative_m<=-2 AND channel_distance_m>250 THEN 1 ELSE 0 END)
                 END AS review_at_60mm
          FROM coverage GROUP BY area ORDER BY area""")]
        result = dict(areas=areas)
        for key,query in {
            "periods":"SELECT count(*) FROM periods",
            "hours":"SELECT count(DISTINCT end_utc) FROM rainfall",
            "rain_grids":"SELECT count(*) FROM (SELECT DISTINCT grid_lat,grid_lon FROM rainfall)",
            "street_hours":"SELECT count(*) FROM street_hour",
            "reports":"SELECT count(*) FROM reports",
            "sources":"SELECT count(DISTINCT source) FROM reports",
            "candidates":"SELECT count(*) FROM review"
        }.items():
            result[key] = db.execute(query).fetchone()[0]
        labels = folder/"verified.csv"
        result["split"] = {"ready":False,"reason":"No verified.csv export"}
        if labels.is_file():
            try:
                with labels.open(encoding="utf-8-sig",newline="") as stream:
                    train,test = split(examples(db,stream))
                result["split"] = dict(ready=True,train=len(train),test=len(test))
            except ValueError as exc:
                result["split"] = dict(ready=False,reason=str(exc))
        return result


if __name__=="__main__":
    print(json.dumps(audit(Path("data")),indent=2))
