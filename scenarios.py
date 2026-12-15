"""Private simulation snapshots, independent of the regenerated pilot layers."""
from datetime import datetime, timezone
import json

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

import accounts
from optimizer import DrainSettings, DrainProfile
from pilot import WINDOWS

router = APIRouter(prefix="/api/scenarios")


class Snapshot(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=64)
    settings: DrainSettings


def prepare(db):
    db.execute("""CREATE TABLE IF NOT EXISTS scenarios(
        id INTEGER PRIMARY KEY AUTOINCREMENT, owner TEXT NOT NULL,
        name TEXT NOT NULL, saved TEXT NOT NULL, settings TEXT NOT NULL)""")


@router.get("")
def history(user=Depends(accounts.staff)):
    with accounts.store() as db:
        prepare(db)
        rows = db.execute("SELECT id,name,saved,settings FROM scenarios WHERE owner=? ORDER BY id DESC",
                          (user["name"],))
        return [dict(dict(row), settings=json.loads(row["settings"])) for row in rows]


@router.post("", status_code=201)
def save(item: Snapshot, user=Depends(accounts.staff)):
    saved = datetime.now(timezone.utc).isoformat()
    with accounts.store() as db:
        prepare(db)
        key = db.execute("INSERT INTO scenarios(owner,name,saved,settings) VALUES(?,?,?,?)",
                         (user["name"], item.name, saved, item.settings.model_dump_json())).lastrowid
    return dict(id=key, saved=saved, **item.model_dump())


@router.delete("/{key}")
def remove(key: int, user=Depends(accounts.staff)):
    with accounts.store() as db:
        prepare(db)
        if not db.execute("DELETE FROM scenarios WHERE owner=? AND id=?", (user["name"],key)).rowcount:
            raise HTTPException(404, "Saved simulation unavailable")
    return {"removed": key}


def prepare_profiles(db):
    db.execute("""CREATE TABLE IF NOT EXISTS drain_profiles(
        owner TEXT NOT NULL, pilot TEXT NOT NULL, settings TEXT NOT NULL,
        PRIMARY KEY(owner,pilot))""")


@router.get("/profiles")
def profiles(user=Depends(accounts.staff)):
    with accounts.store() as db:
        prepare_profiles(db)
        return {row["pilot"]: json.loads(row["settings"]) for row in db.execute(
            "SELECT pilot,settings FROM drain_profiles WHERE owner=?", (user["name"],))}


@router.put("/profiles/{pilot}")
def save_profile(pilot: str, settings: DrainProfile, user=Depends(accounts.staff)):
    if pilot not in WINDOWS:
        raise HTTPException(404, "Unknown pilot area")
    with accounts.store() as db:
        prepare_profiles(db)
        db.execute("""INSERT INTO drain_profiles(owner,pilot,settings) VALUES(?,?,?)
            ON CONFLICT(owner,pilot) DO UPDATE SET settings=excluded.settings""",
            (user["name"], pilot, settings.model_dump_json()))
    return settings
