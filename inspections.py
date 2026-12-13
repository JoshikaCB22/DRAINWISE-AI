"""Staff work orders. Completion evidence never becomes a training observation."""
import json
from contextlib import contextmanager
import sqlite3
from datetime import date, datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, HttpUrl

import accounts
import observations
from pilot import WINDOWS
from rainfall import IST

router = APIRouter(prefix="/api/inspections")


def today():
    return datetime.now(IST).date()


@contextmanager
def orders():
    with accounts.store() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS inspection_reads(
          username TEXT, alert TEXT, PRIMARY KEY(username,alert));
        CREATE TABLE IF NOT EXISTS inspections(
          id INTEGER PRIMARY KEY, segment TEXT, snapshot TEXT, road TEXT, geometry TEXT,
          officer TEXT, due TEXT, assigned_by TEXT, assigned_at TEXT,
          status TEXT DEFAULT 'assigned', started TEXT, closed TEXT,
          notes TEXT, evidence TEXT, version INTEGER DEFAULT 1);
        CREATE UNIQUE INDEX IF NOT EXISTS open_inspection ON inspections(segment)
          WHERE status IN ('assigned','in progress');
        """)
        yield db


class Form(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Schedule(Form):
    officer: str
    due: date


class Assignment(Schedule):
    segment: str
    snapshot: str


class Edit(Schedule):
    version: int


class Action(Form):
    version: int
    action: Literal["start","complete","cancel"]
    notes: str = Field(default="",max_length=1500)
    evidence: HttpUrl | None = None


def validate(db, item):
    if item.due < today():
        raise HTTPException(422,"Choose today or later in India.")
    if not db.execute("SELECT 1 FROM users WHERE active=1 AND role='officer' AND name=?",
                      (item.officer,)).fetchone():
        raise HTTPException(422,"Select an active municipal officer.")


@router.get("")
def queue(user=Depends(accounts.staff)):
    with orders() as db:
        admin = user["role"]=="admin"
        day = today().isoformat()
        rows = []
        for record in db.execute("""SELECT * FROM inspections WHERE ? OR officer=?
                ORDER BY closed IS NOT NULL, due, id""",(admin,user["name"])):
            row = dict(record)
            row["geometry"] = json.loads(row["geometry"])
            row["overdue"] = not row["closed"] and row["due"] < day
            rows.append(row)
        officers = [r[0] for r in db.execute(
            "SELECT name FROM users WHERE role='officer' AND active=1 ORDER BY name")] if admin else []
        return dict(rows=rows,officers=officers,today=day,areas=list(WINDOWS))


@router.post("",status_code=201)
def assign(item: Assignment,user=Depends(accounts.admin)):
    with orders() as db:
        area = item.segment.split("/")[0]
        if area not in WINDOWS:
            raise HTTPException(422,"Unknown pilot area.")
        path = observations.DATA/f"{area}.terrain.geojson"
        if not path.exists():
            raise HTTPException(503,"Road layer unavailable.")
        feature = next((f for f in json.loads(path.read_bytes())["features"]
                        if f["id"]==item.segment and f["properties"]["snapshot"]==item.snapshot
                        and f["properties"]["kind"]=="road"),None)
        if not feature:
            raise HTTPException(409,"Road snapshot changed. Select the road again.")
        db.execute("BEGIN IMMEDIATE")
        validate(db,item)
        try:
            row = db.execute("""INSERT INTO inspections
                (segment,snapshot,road,geometry,officer,due,assigned_by,assigned_at)
                VALUES (?,?,?,?,?,?,?,?)""",(item.segment,item.snapshot,feature["properties"].get("name"),
                json.dumps(feature["geometry"]),item.officer.lower(),item.due.isoformat(),
                user["name"],datetime.now(IST).isoformat()))
        except sqlite3.IntegrityError as exc:
            raise HTTPException(409,"This road already has an open inspection.") from exc
        return {"id":row.lastrowid}


@router.post("/{key}/schedule")
def schedule(key:int,item:Edit,user=Depends(accounts.admin)):
    with orders() as db:
        db.execute("BEGIN IMMEDIATE")
        validate(db,item)
        row = db.execute("""UPDATE inspections SET officer=?,due=?,assigned_by=?,assigned_at=?,
            status='assigned',started=NULL,version=version+1 WHERE id=? AND version=? AND closed IS NULL""",
            (item.officer.lower(),item.due.isoformat(),user["name"],datetime.now(IST).isoformat(),key,item.version))
        if not row.rowcount:
            raise HTTPException(409,"Refresh the queue. This inspection changed or closed.")
        return {"status":"assigned"}


@router.post("/{key}/action")
def transition(key:int,item:Action,user=Depends(accounts.staff)):
    with orders() as db:
        now = datetime.now(IST).isoformat()
        if item.action=="cancel":
            if user["role"]!="admin":
                raise HTTPException(403,"Only administrators may cancel.")
            if not item.notes:
                raise HTTPException(422,"Give a cancellation reason.")
            row = db.execute("""UPDATE inspections SET status='cancelled',notes=?,closed=?,version=version+1
                WHERE id=? AND version=? AND closed IS NULL""",(item.notes,now,key,item.version))
        elif item.action=="start":
            row = db.execute("""UPDATE inspections SET status='in progress',started=?,version=version+1
                WHERE id=? AND officer=? AND version=? AND status='assigned'""",(now,key,user["name"],item.version))
        else:
            url = item.evidence
            if not item.notes or not url or url.scheme!="https" or url.username or url.password:
                raise HTTPException(422,"Provide findings and an HTTPS evidence link without credentials.")
            row = db.execute("""UPDATE inspections SET status='completed',notes=?,evidence=?,closed=?,version=version+1
                WHERE id=? AND officer=? AND version=? AND status='in progress'""",
                (item.notes,str(url),now,key,user["name"],item.version))
        if not row.rowcount:
            raise HTTPException(409,"Refresh the queue and check the assigned officer and status.")
        return {"id":key}


def notices(db,user):
    day = today()
    read = {r[0] for r in db.execute("SELECT alert FROM inspection_reads WHERE username=?",
                                    (user["name"],))}
    items = []
    for row in db.execute("""SELECT id,segment,officer,due,status,assigned_at,closed
            FROM inspections WHERE status!='cancelled' AND (? OR officer=?)
            ORDER BY closed IS NOT NULL, closed DESC, due, id""",
            (user["role"]=="admin",user["name"])):
        kinds = []
        if row["status"]=="completed":
            kinds.append("completed")
        else:
            remaining = (date.fromisoformat(row["due"])-day).days
            if remaining<=1:
                kinds.append("overdue" if remaining<0 else "today" if remaining==0 else "tomorrow")
            if row["status"]=="assigned":
                kinds.append("assigned")
        for kind in kinds:
            key = f"{row['id']}/{row['assigned_at']}/{kind}"
            items.append(dict(row,key=key,kind=kind,read=key in read))
    return items


@router.get("/notifications")
def notifications(user=Depends(accounts.staff)):
    with orders() as db:
        return notices(db,user)


class Receipt(Form):
    keys: list[str] = Field(min_length=1)


@router.post("/notifications/read")
def mark_read(receipt:Receipt,user=Depends(accounts.staff)):
    with orders() as db:
        db.execute("BEGIN IMMEDIATE")
        items = notices(db,user)
        keys = set(receipt.keys)
        if keys.difference(item["key"] for item in items):
            raise HTTPException(409,"Notifications changed. Refresh and try again.")
        db.executemany("INSERT OR IGNORE INTO inspection_reads VALUES (?,?)",
                       [(user["name"],key) for key in keys])
        return notices(db,user)
