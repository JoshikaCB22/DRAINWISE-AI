"""Append-only local archive of additional ERA5 event windows."""
import json
import sqlite3
from contextlib import closing
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.request import urlopen

from pydantic import BaseModel, Field
from rainfall import IST, POINTS, endpoint, process

DATA = Path(__file__).resolve().parent/"data"


class Window(BaseModel):
    storm: str = Field(pattern=r"^[a-z][a-z0-9_-]{2,39}$")
    start: date
    end: date


def check(db, event):
    if event.end >= datetime.now(IST).date() or not 0 <= (event.end-event.start).days < 31:
        raise ValueError("Choose 1–31 completed calendar days in IST.")
    if db.execute("""SELECT 1 FROM periods WHERE storm=? OR
            (start_day<=? AND end_day>=?)""",
            (event.storm,event.end.isoformat(),event.start.isoformat())).fetchone():
        raise ValueError("Event ID or dates overlap an existing period.")


def append(db, event, payload):
    check(db, event)
    rows = list(process(payload, event.start, event.end))
    count = 24*((event.end-event.start).days+1)
    if len(rows) != count*len(POINTS) or any(r["precip_6h_mm"] is None for r in rows):
        raise ValueError("Incomplete rainfall. Try an older window or retry later.")
    db.execute("INSERT INTO periods VALUES (?,?,?)",
               (event.storm,event.start.isoformat(),event.end.isoformat()))
    db.executemany("""INSERT INTO rainfall VALUES (:area,:end_utc,:end_ist,:model,
        :grid_lat,:grid_lon,:precip_1h_mm,:precip_3h_mm,:precip_6h_mm)""",rows)
    return count


def read_archive(folder):
    path = folder/"event_archive.sqlite"
    if not path.exists():
        return []
    with closing(sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='imports'").fetchone():
            return []
        return db.execute("SELECT storm,start,end,payload FROM imports ORDER BY start").fetchall()


def replay(db, folder):
    for storm,start,end,payload in read_archive(folder):
        append(db,Window(storm=storm,start=start,end=end),json.loads(payload))


def add_event(event, actor):
    dbfile = DATA/"features.sqlite"
    if not dbfile.is_file():
        raise ValueError("Build the multi-event database first.")
    with closing(sqlite3.connect(dbfile)) as db:
        if not db.execute("SELECT count(*) FROM periods").fetchone()[0]:
            raise ValueError("Rebuild features with --events events.csv before import.")
        check(db,event)
        url = endpoint(event.start,event.end)
        with urlopen(url,timeout=90) as response:
            payload = json.load(response)
        db.execute("ATTACH DATABASE ? AS archive",(str(DATA/"event_archive.sqlite"),))
        with db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS archive.imports(
                storm TEXT PRIMARY KEY,start TEXT,end TEXT,payload TEXT,url TEXT,
                imported_by TEXT,imported_at TEXT)""")
            hours = append(db,event,payload)
            db.execute("INSERT INTO archive.imports VALUES(?,?,?,?,?,?,?)",
                       (event.storm,event.start.isoformat(),event.end.isoformat(),
                        json.dumps(payload,allow_nan=False),url,actor,datetime.now(timezone.utc).isoformat()))
    return {"storm":event.storm,"hours_per_area":hours}


def extra_rain(area, enabled):
    result=[]
    for storm,start,end,payload in read_archive(DATA):
        if enabled.get(storm):
            hours=[dict(time=r["end_ist"],mm=[r["precip_1h_mm"],r["precip_3h_mm"],r["precip_6h_mm"]])
                   for r in process(json.loads(payload),date.fromisoformat(start),date.fromisoformat(end))
                   if r["area"]==area]
            result.append(dict(storm=storm,start=start,end=end,hours=hours))
    return result
