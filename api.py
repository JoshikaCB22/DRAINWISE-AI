"""Local historical pilot API and same-origin dashboard."""
import json
import csv
from pathlib import Path
from itertools import pairwise
from landcover import sample
from features import project, midpoint, context

from fastapi import FastAPI, HTTPException, Depends
from fastapi.responses import JSONResponse
import accounts
import inspections
import event_store
import sqlite3
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from pilot import WINDOWS
from extract_channels import channel_layer
from weather import get_weather
from optimizer import Scenario, optimize
from ponding_api import PondingInput, predict
from observations import router
import scenarios

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
app = FastAPI(title="Drainwise AI | Historical pilot")
app.include_router(router)
app.include_router(accounts.router)
app.include_router(inspections.router)
app.include_router(scenarios.router)


@app.middleware("http")
async def local_only(request, call_next):
    origin = request.headers.get("origin")
    if request.url.hostname not in ("localhost","127.0.0.1","testserver") or (
            request.method != "GET" and origin and origin != str(request.base_url).rstrip("/")):
        return JSONResponse({"detail":"Local requests only"},status_code=403)
    result = await call_next(request)
    if request.url.path.startswith("/api/"):
        result.headers["Cache-Control"] = "no-store"
    return result



app.add_middleware(GZipMiddleware, minimum_size=1000)
app.mount("/assets", StaticFiles(directory=ROOT/"dist", check_dir=False), name="assets")


@app.get("/")
def home():
    if not (ROOT/"dist/main.js").exists():
        raise HTTPException(503, "Run npm ci and npm run build first")
    return FileResponse(ROOT/"ui/index.html")


def validate(area):
    if area not in WINDOWS:
        raise HTTPException(404, "Unknown pilot area")


@app.get("/api/areas", dependencies=[Depends(accounts.current)])
def areas():
    return list(WINDOWS)


@app.get("/api/rain/{area}", dependencies=[Depends(accounts.current)])
def rain(area: str):
    validate(area)
    events = []
    enabled = accounts.dataset_settings()
    with (ROOT/"events.csv").open(newline="") as stream:
        for event in csv.DictReader(stream):
            if not enabled[event["storm"]]:
                continue
            file = DATA / f"rain_{event['start']}_{event['end']}.csv"
            if not file.exists():
                continue
            with file.open(newline="") as rows:
                hours = [dict(time=r["end_ist"], mm=[float(r[k]) if r[k] else None
                         for k in ("precip_1h_mm", "precip_3h_mm", "precip_6h_mm")])
                         for r in csv.DictReader(rows) if r["area"] == area]
            if hours:
                events.append(dict(**event, hours=hours))
    events.extend(event_store.extra_rain(area,enabled))
    if not events and not any(DATA.glob("rain_*.csv")):
        raise HTTPException(503, "Generate rainfall files with rainfall.py")
    return events


@app.get("/api/map/{area}", dependencies=[Depends(accounts.current)])
def layers(area: str):
    validate(area)
    try:
        roads = json.loads((DATA/f"{area}.terrain.geojson").read_bytes())["features"]
        network = json.loads((DATA/f"{area}.drainage.geojson").read_bytes())
    except FileNotFoundError:
        raise HTTPException(503, "Generate pilot layers, then run terrain.py and drainage.py")
    if not roads:
        raise HTTPException(503, "Road layer empty")
    coverage = network["summary"].get("channel_context")
    if coverage != (channel_layer(DATA,area) or {}).get("channel_context"):
        raise HTTPException(409, "Rebuild the drainage network and feature database.")
    roads_date = {f["properties"]["snapshot"] for f in roads}
    dates = {f["properties"]["snapshot"] for f in network["features"]
             if f["geometry"]["type"] == "LineString"}
    if len(roads_date)!=1 or None in roads_date or (dates and dates != (
            {coverage["snapshot"]} if coverage else roads_date)):
        raise HTTPException(409, "Rebuild layers from the same OSM snapshot")
    edges = [edge for f in network["features"] if f["geometry"]["type"] == "LineString"
             for edge in pairwise(map(project, f["geometry"]["coordinates"]))]
    for road in roads:
        point = midpoint(list(map(project, road["geometry"]["coordinates"])))
        lon, lat, distance, _, at_edge = context(area, point, edges, coverage)
        cover, share, water = sample(lon, lat)
        road["properties"].update(land_cover=cover, built_up_pct=share, water_distance_m=water)
        road["properties"].update(channel_distance_m=distance, edge_window=at_edge)
    return dict(roads=roads, network=network, snapshot=roads_date.pop(), bounds=WINDOWS[area])


@app.get("/api/weather/{area}", dependencies=[Depends(accounts.current)])
def weather(area: str):
    validate(area)
    try:
        return get_weather(area)
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as exc:
        raise HTTPException(503, "Weather unavailable or outdated") from exc


@app.post("/api/optimize", dependencies=[Depends(accounts.staff)])
def plan(scenario: Scenario):
    return optimize(scenario)


@app.get("/health")
def health():
    if not all((ROOT/"dist"/name).is_file() for name in ("main.js","main.css")):
        raise HTTPException(503, "Bundle missing")
    return {"status":"ready"}

@app.post("/api/admin/events",status_code=201)
def import_window(event:event_store.Window,user=Depends(accounts.admin)):
    try:
        return event_store.add_event(event,user["name"])
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from exc
    except (OSError,KeyError,TypeError) as exc:
        raise HTTPException(502,"Rainfall provider unavailable or response incomplete.") from exc
    except sqlite3.Error as exc:
        raise HTTPException(409,"Import failed. Check the feature database and archive.") from exc


@app.post("/api/ponding", dependencies=[Depends(accounts.staff)])
def custom_ponding(scenario: PondingInput):
    try:
        return predict(scenario)
    except ImportError as exc:
        raise HTTPException(503, "Install the updated model dependencies") from exc
