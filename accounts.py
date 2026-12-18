"""Local pilot accounts. Bootstrap happens only in the host terminal."""
import getpass
from hosting import public_host
import event_store
import csv
import hashlib
import secrets
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, SecretStr

DB = Path(__file__).resolve().parent/"data/accounts.sqlite"
router = APIRouter(prefix="/api")
COOKIE = "drainwise_session"
TTL = 8*3600


@contextmanager
def store():
    DB.parent.mkdir(exist_ok=True)
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    try:
        with db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS users(name TEXT PRIMARY KEY COLLATE NOCASE,
              role TEXT, salt BLOB, digest BLOB, active INTEGER DEFAULT 1,
              failures INTEGER DEFAULT 0, blocked INTEGER DEFAULT 0);
            CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,name TEXT,expires INTEGER);
            CREATE TABLE IF NOT EXISTS hidden(storm TEXT PRIMARY KEY);
            CREATE TABLE IF NOT EXISTS settings(id INTEGER PRIMARY KEY, intake INTEGER);
            INSERT OR IGNORE INTO settings VALUES(1,1);""")
            yield db
    finally:
        db.close()


class Login(BaseModel):
    name: str = Field(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,49}$")
    password: SecretStr = Field(min_length=12,max_length=256)


class Account(Login):
    role: Literal["admin","officer","investigator"]


def digest(password,salt):
    return hashlib.pbkdf2_hmac("sha256",password.get_secret_value().encode(),salt,600000)


def create(item, bootstrap=False):
    salt = secrets.token_bytes(16)
    with store() as db:
        db.execute("BEGIN IMMEDIATE")
        if bootstrap and db.execute("SELECT 1 FROM users").fetchone():
            raise HTTPException(409,"Already initialized")
        try:
            db.execute("INSERT INTO users(name,role,salt,digest) VALUES(?,?,?,?)",
                       (item.name.lower(),item.role,salt,digest(item.password,salt)))
        except sqlite3.IntegrityError as exc:
            raise HTTPException(409,"Username unavailable") from exc


def setup():
    with store() as db:
        if db.execute("SELECT 1 FROM users").fetchone():
            return
    print("Create the local admin account. Password must be 12–256 characters.")
    while True:
        password = getpass.getpass("Admin password: ")
        if 12 <= len(password) <= 256 and password == getpass.getpass("Confirm password: "):
            create(Account(name="admin",password=password,role="admin"),bootstrap=True)
            return
        print("Check length and confirmation.")


def token_hash(value):
    return hashlib.sha256(value.encode()).hexdigest()


def current(request: Request):
    token = request.cookies.get(COOKIE)
    if token:
        with store() as db:
            row = db.execute("""SELECT u.name,u.role FROM users u JOIN sessions s ON u.name=s.name
                WHERE s.token=? AND s.expires>? AND u.active=1""",(token_hash(token),time.time())).fetchone()
            if row:
                return dict(row)
    raise HTTPException(401,"Sign in required")


def require(*roles):
    def check(user=Depends(current)):
        if user["role"] not in roles:
            raise HTTPException(403,"Role does not permit this action")
        return user
    return check


staff = require("admin","officer")
admin = require("admin")
submitter = require("admin","investigator")


@router.post("/login")
def login(item: Login, response: Response):
    now = int(time.time())
    with store() as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT * FROM users WHERE name=?",(item.name,)).fetchone()
        if row and row["blocked"] > now:
            raise HTTPException(429,"Try again in one minute")
        candidate = digest(item.password,row["salt"] if row else bytes(16))
        if row and row["active"] and secrets.compare_digest(candidate,row["digest"]):
            token = secrets.token_urlsafe(32)
            db.execute("DELETE FROM sessions WHERE expires<=?",(now,))
            db.execute("INSERT INTO sessions VALUES(?,?,?)",(token_hash(token),row["name"],now+TTL))
            db.execute("UPDATE users SET failures=0,blocked=0 WHERE name=?",(item.name,))
            response.set_cookie(COOKIE,token,secure=bool(public_host()),httponly=True,samesite="strict",max_age=TTL)
            return dict(name=row["name"],role=row["role"])
        if row:
            count = row["failures"]+1
            db.execute("UPDATE users SET failures=?,blocked=? WHERE name=?",
                       (count%5,now+60 if count>=5 else 0,item.name))
    raise HTTPException(401,"Invalid username or password")


@router.get("/me")
def me(user=Depends(current)):
    return user


@router.post("/logout")
def logout(request: Request,response: Response):
    with store() as db:
        db.execute("DELETE FROM sessions WHERE token=?",(token_hash(request.cookies.get(COOKIE,"")),))
    response.delete_cookie(COOKIE,secure=bool(public_host()))
    return {"ok":True}


def intake():
    with store() as db:
        return bool(db.execute("SELECT intake FROM settings WHERE id=1").fetchone()[0])


@router.get("/admin")
def management(user=Depends(admin)):
    with store() as db:
        return dict(users=[dict(r) for r in db.execute("SELECT name,role,active FROM users ORDER BY name")],
                    intake=intake(), datasets=dataset_settings())


@router.post("/admin/users")
def add(item: Account,user=Depends(admin)):
    create(item)
    return {"ok":True}


@router.post("/admin/users/{name}")
def toggle(name:str,active:bool,user=Depends(admin)):
    if name.lower()==user["name"]:
        raise HTTPException(409,"Cannot disable your own account")
    with store() as db:
        if not db.execute("UPDATE users SET active=? WHERE name=?",(active,name)).rowcount:
            raise HTTPException(404,"Unknown account")
        db.execute("DELETE FROM sessions WHERE name=? COLLATE NOCASE",(name,))
    return {"ok":True}


@router.post("/admin/intake")
def set_intake(enabled:bool,user=Depends(admin)):
    with store() as db:
        db.execute("UPDATE settings SET intake=? WHERE id=1",(enabled,))
    return {"ok":True}


if __name__=="__main__":
    setup()

def dataset_settings():
    with store() as db, Path(__file__).with_name("events.csv").open(newline="") as f:
        hidden = {r[0] for r in db.execute("SELECT storm FROM hidden")}
        names = [r["storm"] for r in csv.DictReader(f)]
        names.extend(row[0] for row in event_store.read_archive(event_store.DATA))
        return {name:name not in hidden for name in names}


@router.post("/admin/datasets/{storm}")
def set_dataset(storm:str,enabled:bool,user=Depends(admin)):
    if storm not in dataset_settings():
        raise HTTPException(404,"Unknown event")
    with store() as db:
        if enabled:
            db.execute("DELETE FROM hidden WHERE storm=?",(storm,))
        else:
            db.execute("INSERT OR IGNORE INTO hidden VALUES(?)",(storm,))
    return {"ok":True}


_setup = None


def enable_setup():
    global _setup
    with store() as db:
        if db.execute("SELECT 1 FROM users").fetchone():
            _setup = None
            return None
    code = secrets.token_urlsafe(18)
    _setup = (token_hash(code), time.monotonic()+1800)
    return code


class FirstAdmin(BaseModel):
    code: SecretStr
    password: SecretStr = Field(min_length=12, max_length=256)


@router.get("/setup")
def setup_state():
    return {"required": _setup is not None}


@router.post("/setup")
def initialize(item: FirstAdmin):
    global _setup
    pending = _setup
    if not pending or time.monotonic() >= pending[1] or not secrets.compare_digest(
            pending[0], token_hash(item.code.get_secret_value())):
        raise HTTPException(403, "Invalid or expired setup code. Check the Compose terminal.")
    create(Account(name="admin", role="admin", password=item.password), bootstrap=True)
    _setup = None
    return {"ok": True}
