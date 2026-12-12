"""Local historical pilot API and same-origin dashboard."""
import json
import csv
from pathlib import Path
from itertools import pairwise
from features import project, midpoint, context

from fastapi import FastAPI, HTTPException
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from pilot import WINDOWS
from weather import get_weather
from optimizer import Scenario, optimize
from observations import router

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
app = FastAPI(title="Drainwise AI | Historical pilot")
app.include_router(router)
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


@app.get("/api/areas")
def areas():
    return list(WINDOWS)


@app.get("/api/rain/{area}")
def rain(area: str):
    validate(area)
    events = []
    with (ROOT/"events.csv").open(newline="") as stream:
        for event in csv.DictReader(stream):
            file = DATA / f"rain_{event['start']}_{event['end']}.csv"
            if not file.exists():
                continue
            with file.open(newline="") as rows:
                hours = [dict(time=r["end_ist"], mm=[float(r[k]) if r[k] else None
                         for k in ("precip_1h_mm", "precip_3h_mm", "precip_6h_mm")])
                         for r in csv.DictReader(rows) if r["area"] == area]
            if hours:
                events.append(dict(**event, hours=hours))
    if not events:
        raise HTTPException(503, "Generate rainfall files with rainfall.py")
    return events


@app.get("/api/map/{area}")
def layers(area: str):
    validate(area)
    try:
        roads = json.loads((DATA/f"{area}.terrain.geojson").read_bytes())["features"]
        network = json.loads((DATA/f"{area}.drainage.geojson").read_bytes())
    except FileNotFoundError:
        raise HTTPException(503, "Generate pilot layers, then run terrain.py and drainage.py")
    if not roads:
        raise HTTPException(503, "Road layer empty")
    dates = {f["properties"]["snapshot"] for f in roads+network["features"]
             if f["geometry"]["type"] == "LineString"}
    if len(dates) != 1 or None in dates:
        raise HTTPException(409, "Rebuild layers from the same OSM snapshot")
    edges = [edge for f in network["features"] if f["geometry"]["type"] == "LineString"
             for edge in pairwise(map(project, f["geometry"]["coordinates"]))]
    for road in roads:
        point = midpoint(list(map(project, road["geometry"]["coordinates"])))
        _, _, distance, _, at_edge = context(area, point, edges)
        road["properties"].update(channel_distance_m=distance, edge_window=at_edge)
    return dict(roads=roads, network=network, snapshot=dates.pop(), bounds=WINDOWS[area])


@app.get("/api/weather/{area}")
def weather(area: str):
    validate(area)
    try:
        return get_weather(area)
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as exc:
        raise HTTPException(503, "Weather unavailable or outdated") from exc


@app.post("/api/optimize")
def plan(scenario: Scenario):
    return optimize(scenario)
