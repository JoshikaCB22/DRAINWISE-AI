"""Local-only evidence register. Keep records separate from regenerated features."""
import base64
import csv
import io
import json
import sqlite3
from collections import Counter
from contextlib import contextmanager, closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

import accounts
from fastapi import Depends, APIRouter, HTTPException, Response
from PIL import Image, ImageOps
from pydantic import ValidationError, BaseModel, Field, HttpUrl, ConfigDict

from ml import FIELDS, examples, partition, split
from pilot import WINDOWS
from rainfall import IST

DATA = Path(__file__).resolve().parent/"data"
router = APIRouter(prefix="/api/observations")


@contextmanager
def database():
    DATA.mkdir(exist_ok=True)
    with closing(sqlite3.connect(DATA/"observations.sqlite")) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("""CREATE TABLE IF NOT EXISTS observations(
            id INTEGER PRIMARY KEY, segment_id TEXT, snapshot TEXT, observed_utc TEXT,
            outcome TEXT, source_url TEXT, depth_cm REAL, photo BLOB,
            status TEXT DEFAULT 'pending', reviewer TEXT, independent_verifier TEXT)""")
        db.execute("BEGIN IMMEDIATE")
        if "submitted_by" not in {r[1] for r in db.execute("PRAGMA table_info(observations)")}:
            db.execute("ALTER TABLE observations ADD COLUMN submitted_by TEXT")
            db.execute("DROP INDEX IF EXISTS unique_active")
        db.execute("""CREATE UNIQUE INDEX IF NOT EXISTS unique_active ON observations(segment_id,observed_utc)
            WHERE status!='rejected' AND submitted_by IS NOT NULL""")
        yield db


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    segment_id: str
    snapshot: str
    observed_utc: datetime
    outcome: Literal["dry", "flooded"]
    source_url: HttpUrl | None = None
    depth_cm: float | None = Field(default=None, ge=0)
    photo: str | None = Field(default=None, max_length=7000000)


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["approve", "reject"]
    stage: Literal["pending", "reviewed"]
    geometry_checked: bool


def clean_photo(encoded):
    if not encoded:
        return None
    try:
        raw = base64.b64decode(encoded, validate=True)
        with Image.open(io.BytesIO(raw), formats=["JPEG", "PNG"]) as image:
            if image.width*image.height > 20000000:
                raise ValueError()
            copy = ImageOps.exif_transpose(image).convert("RGB")
            copy.thumbnail((2000, 2000))
            output = io.BytesIO()
            copy.save(output, "JPEG", quality=90)
            return output.getvalue()
    except (ValueError, OSError, Image.DecompressionBombError, SyntaxError) as exc:
        raise HTTPException(422, "Use a valid JPEG or PNG up to 20 megapixels.") from exc


@router.post("", status_code=201)
def submit(item: Record, user=Depends(accounts.submitter)):
    if not accounts.intake():
        raise HTTPException(409, "Observation intake is paused")
    prepared = prepare(item,{})
    try:
        with database() as db:
            return insert(db, prepared, user["name"])
    except sqlite3.IntegrityError as exc:
        raise HTTPException(409, "An observation already exists at this segment and time.") from exc


def prepare(item, layers):
    area = item.segment_id.split("/")[0]
    if area not in WINDOWS:
        raise HTTPException(422, "Unknown pilot area")
    if area not in layers:
        layer = DATA/f"{area}.terrain.geojson"
        if not layer.exists():
            raise HTTPException(503, "Road layer unavailable")
        layers[area] = {(f["id"], f["properties"]["snapshot"]): f
                        for f in json.loads(layer.read_bytes())["features"]
                        if f["properties"]["kind"] == "road"}
    feature = layers[area].get((item.segment_id,item.snapshot))
    if feature is None:
        raise HTTPException(409, "Unknown road or changed snapshot. Check the selected road.")
    stamp = item.observed_utc
    if stamp.tzinfo is None or stamp > datetime.now(timezone.utc):
        raise HTTPException(422, "Use a past time with a timezone.")
    if item.depth_cm is not None and ((item.outcome == "dry") != (item.depth_cm == 0)):
        raise HTTPException(422, "Depth conflicts with the reported condition.")
    url = item.source_url
    if url and (url.scheme != "https" or url.username or url.password):
        raise HTTPException(422, "Use an HTTPS link without credentials.")
    photo = clean_photo(item.photo)
    if not url and not photo:
        raise HTTPException(422, "Attach a photo or an HTTPS evidence link.")
    return item, feature, stamp.astimezone(timezone.utc).isoformat(), photo


def insert(db, prepared, actor):
    item, feature, stamp, photo = prepared
    url = item.source_url
    db.execute("""CREATE TABLE IF NOT EXISTS road_snapshots(
        segment_id TEXT, snapshot TEXT, feature TEXT, PRIMARY KEY(segment_id,snapshot))""")
    db.execute("INSERT OR IGNORE INTO road_snapshots VALUES(?,?,?)",
               (item.segment_id,item.snapshot,json.dumps(feature)))
    row = db.execute("""INSERT INTO observations
        (segment_id,snapshot,observed_utc,outcome,source_url,depth_cm,photo,submitted_by)
        VALUES (?,?,?,?,?,?,?,?)""", (item.segment_id, item.snapshot,
        stamp, item.outcome,
        str(url) if url else None, item.depth_cm, photo, actor))
    return {"id": row.lastrowid}


COLUMNS = ["segment_id","snapshot","observed_utc","outcome","source_url","depth_cm"]


class Batch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    content: str = Field(max_length=1000000)
    commit: bool = Field(default=False, strict=True)


@router.post("/import")
def import_csv(batch: Batch, user=Depends(accounts.admin)):
    if not accounts.intake():
        raise HTTPException(409, "Observation intake is paused")
    reader = csv.reader(io.StringIO(batch.content.lstrip("\ufeff"), newline=""), strict=True)
    layers, seen, errors, prepared = {}, set(), [], []
    try:
        if next(reader, None) != COLUMNS:
            raise HTTPException(422, "Use the downloaded CSV header without changes.")
        for number, values in enumerate(reader, 2):
            if number > 501:
                raise HTTPException(422, "Limit each import to 500 records.")
            if len(values) != len(COLUMNS):
                errors.append([number, "Expected six fields."])
                continue
            row = dict(zip(COLUMNS, (v.strip() for v in values)))
            row["depth_cm"] = row["depth_cm"] or None
            try:
                if "T" not in row["observed_utc"]:
                    raise HTTPException(422, "Use ISO date and time with T and a timezone.")
                entry = prepare(Record(**row), layers)
            except ValidationError as exc:
                issue = exc.errors()[0]
                errors.append([number, f"{issue['loc'][0]} · {issue['msg']}"])
                continue
            except HTTPException as exc:
                errors.append([number, exc.detail])
                continue
            key = (entry[0].segment_id,entry[2])
            if key in seen:
                errors.append([number, "Duplicate segment and time in file."])
                continue
            seen.add(key)
            prepared.append((number,entry))
    except csv.Error as exc:
        raise HTTPException(422, f"Malformed CSV near line {reader.line_num}.") from exc
    if not prepared and not errors:
        raise HTTPException(422, "Add observations below the header.")
    valid = []
    with database() as db:
        for number, entry in prepared:
            if db.execute("""SELECT 1 FROM observations WHERE segment_id=? AND observed_utc=?
                    AND status!='rejected' AND submitted_by IS NOT NULL""",
                    (entry[0].segment_id,entry[2])).fetchone():
                errors.append([number,"Already recorded at this segment and time."])
            else:
                valid.append(entry)
        save = batch.commit and not errors
        if save:
            for entry in valid:
                insert(db, entry, user["name"])
    return dict(saved=len(valid) if save else 0, errors=sorted(errors),
                preview=[dict(segment_id=item.segment_id, time=stamp, outcome=item.outcome,
                              depth=item.depth_cm, url=str(item.source_url))
                         for item, _, stamp, _ in valid])


@router.get("")
def records(user=Depends(accounts.current)):
    return load_records(user)[0]


def load_records(user):
    with database() as db:
        rows = [dict(r) for r in db.execute("""SELECT id,submitted_by,segment_id,snapshot,observed_utc,
            source_url,outcome,depth_cm,status,reviewer,independent_verifier,
            photo IS NOT NULL AS has_photo FROM observations WHERE ? OR submitted_by=? ORDER BY id DESC""",
            (user["role"]!="investigator",user["name"]))]

    return rows, annotate(rows)


@router.get("/{key}/photo")
def photo(key: int, user=Depends(accounts.current)):
    with database() as db:
        row = db.execute("SELECT photo FROM observations WHERE id=? AND (? OR submitted_by=?)",
                         (key,user["role"]!="investigator",user["name"])).fetchone()
        if not row or not row[0]:
            raise HTTPException(404, "Photo unavailable")
        return Response(row[0], media_type="image/jpeg", headers={"Cache-Control":"no-store"})


@router.post("/{key}/review")
def review(key: int, decision: Decision, user=Depends(accounts.staff)):
    if decision.action == "approve" and not decision.geometry_checked:
        raise HTTPException(422, "Confirm the source, time and historical geometry.")
    first = decision.stage == "pending"
    field = "reviewer" if first else "independent_verifier"
    status = "rejected" if decision.action == "reject" else ("reviewed" if first else "approved")
    with database() as db:
        updated = db.execute(f"""UPDATE observations SET {field}=?,status=? WHERE id=? AND status=?
            AND submitted_by IS NOT NULL AND submitted_by!=? AND lower(coalesce(reviewer,''))!=lower(?)""",
            (user["name"], status, key, decision.stage, user["name"], user["name"]))
        if not updated.rowcount:
            raise HTTPException(409, "Use a different reviewer or refresh the review queue.")
    return {"status": status}


def label_csv(rows):
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=FIELDS, extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        writer.writerow(dict(row, geometry_checked="yes"))
    return stream.getvalue()


def annotate(rows):
    approved = [r for r in rows if r["status"] == "approved"]
    seen = {}
    try:
        with closing(sqlite3.connect((DATA/"features.sqlite").as_uri()+"?mode=ro", uri=True)) as db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN")
            periods = [dict(r) for r in db.execute("SELECT * FROM periods ORDER BY start_day DESC")]
            for row in approved:
                row.update(eligible=False, eligibility="Missing submitter or HTTPS evidence link")
                if not row["submitted_by"] or not row["source_url"]:
                    continue
                try:
                    sample = examples(db, io.StringIO(label_csv([row])))[0]
                    row["sample"] = {k: sample[k] for k in ("event","time","way","y")}
                except ValueError as exc:
                    row["eligibility"] = str(exc).split(" at row ")[0]
                    continue
                street = db.execute("SELECT osm_way,lon,lat FROM streets WHERE id=?",
                                    (row["segment_id"],)).fetchone()
                key = (*street, row["observed_utc"])
                if key in seen:
                    for item in (row,seen[key]):
                        item.update(eligible=False, conflict=True, eligibility="Overlapping pilot records require manual reconciliation")
                else:
                    seen[key] = row
                    row.update(eligible=True, eligibility="Evidence, road snapshot and rainfall hours match")
            return periods
    except sqlite3.Error:
        for row in approved:
            row.update(eligible=False, eligibility="Multi-event feature database unavailable")


def coverage_matrix(rows, periods, train, test):
    # Preserve empty combinations and use the same sample objects as partition().
    groups = {(p["storm"],area): [] for p in periods for area in WINDOWS}
    training = {id(s) for s in train}
    testing = {id(s) for s in test}
    for row in rows:
        area = row["segment_id"].split("/")[0]
        day = datetime.fromisoformat(row["observed_utc"]).astimezone(IST).date().isoformat()
        event = next((p["storm"] for p in periods if p["start_day"]<=day<=p["end_day"]),None)
        row["event"] = event
        row["area"] = area
        groups.setdefault((event,area),[]).append(row)
    cells = []
    for (event,area), group in groups.items():
        status = Counter(r["status"] for r in group)
        valid = [r["sample"] for r in group if r.get("eligible")]
        reasons = Counter(r["eligibility"] for r in group
                          if r["status"]=="approved" and not r["eligible"])
        dry = sum(s["y"]==0 for s in valid)
        n_train = sum(id(s) in training for s in valid)
        n_test = sum(id(s) in testing for s in valid)
        cells.append(dict(event=event,area=area,total=len(group),pending=status["pending"],
                          reviewed=status["reviewed"],rejected=status["rejected"],
                          approved=status["approved"],exclusions=reasons,
                          dry=dry,flooded=len(valid)-dry,ways=len({s["way"] for s in valid}),
                          train=n_train,test=n_test,withheld=len(valid)-n_train-n_test))
    return cells


def collection_plan(periods, samples, train, test):
    """Lower bounds for a feasible split, without inventing observations."""
    if periods is None:
        return None
    events = [p["storm"] for p in sorted(periods, key=lambda p: p["start_day"])]
    if len(events) < 3:
        return {"extra_events": 3-len(events)}
    current = test[0]["event"] if test else None
    # An early holdout may leave too few prior windows. Plan against a later
    # event and assume its new observations will use distinct OSM ways.
    proposed = current not in events[2:]
    if proposed:
        train, test = samples, []
    target = events[-1] if proposed else current
    covered = {s["event"] for s in train}
    available = [e for e in events[:events.index(target)] if e not in covered]
    missing_events = max(0, 2-len(covered))

    def missing(group):
        present = {s["y"] for s in group}
        return [label for y, label in enumerate(("dry", "flooded")) if y not in present]

    training, testing = missing(train), missing(test)
    # One verified record can satisfy an event gap and a class gap together.
    return dict(extra_events=0, target=target, proposed=proposed,
                training=training, testing=testing, missing_events=missing_events,
                available=available, minimum=max(missing_events, len(training))+len(testing))


def readiness(rows, periods=None):
    approved = [r for r in rows if r["status"] == "approved"]
    samples = [r["sample"] for r in approved if r["eligible"]]
    train, test = partition(samples)
    blockers = []
    if any(r.get("conflict") for r in approved):
        blockers.append("Resolve overlapping pilot records before exporting labels.")
    try:
        split(samples)
    except ValueError as exc:
        blockers.append(str(exc) if samples else "No approved observations qualify for export yet.")

    def counts(group):
        flooded = sum(r["y"] for r in group)
        return dict(events=len({r["event"] for r in group}), dry=len(group)-flooded, flooded=flooded)

    return dict(ready=not blockers, blockers=blockers, approved=len(approved),
                collection=collection_plan(periods, samples, train, test),
                matrix=coverage_matrix(rows,periods,train,test) if periods is not None else None,
                pending=sum(r["status"] in ("pending","reviewed") for r in rows),
                eligible=len(samples), train=counts(train), test=counts(test),
                held_event=test[0]["event"] if test else None,
                withheld=len(samples)-len(train)-len(test),
                exclusions=Counter(r["eligibility"] for r in approved if not r["eligible"]))


@router.get("/quality")
def quality(user=Depends(accounts.staff)):
    rows, periods = load_records(user)
    return readiness(rows, periods)


@router.get("/review-queue")
def review_queue(user=Depends(accounts.staff)):
    rows, periods = load_records(user)
    return {"rows": rows, "readiness": readiness(rows,periods)}


@router.get("/labels.csv")
def export(user=Depends(accounts.staff)):
    approved = [r for r in records(user) if r["status"] == "approved" and r["submitted_by"]]
    if any(r.get("conflict") for r in approved):
        raise HTTPException(409, "Overlapping pilot records require manual reconciliation.")
    accepted = [r for r in approved if r["eligible"]]
    if not accepted:
        raise HTTPException(409, "No approved records match the ML evidence and event requirements.")
    return Response(label_csv(accepted), media_type="text/csv", headers={
        "Content-Disposition": "attachment; filename=verified.csv",
        "X-Excluded": str(len(approved)-len(accepted)), "Cache-Control":"no-store"})


@router.get("/historical")
def historical(area: str, user=Depends(accounts.current)):
    """Public leads only. No observation, outcome or reviewer data."""
    if area not in WINDOWS:
        raise HTTPException(400, "Unknown pilot area")
    try:
        with closing(sqlite3.connect((DATA/"features.sqlite").as_uri()+"?mode=ro", uri=True)) as db:
            db.row_factory = sqlite3.Row
            rows = db.execute("""
                SELECT r.report_id, r.storm, r.report_date, r.road, r.source,
                       c.id, c.snapshot
                FROM reports r LEFT JOIN review c
                  ON c.report_id=r.report_id AND c.area=r.area
                WHERE r.area=?
                ORDER BY r.report_date DESC, r.report_id, c.id
            """, (area,))
            leads = {}
            for row in rows:
                lead = leads.setdefault(row["report_id"], dict(
                    event=row["storm"], published=row["report_date"],
                    road=row["road"], source=row["source"], candidates=[]))
                if row["id"]:
                    lead["candidates"].append(dict(id=row["id"], snapshot=row["snapshot"]))
            return list(leads.values())
    except sqlite3.Error as exc:
        raise HTTPException(503, "Rebuild the historical feature database") from exc
