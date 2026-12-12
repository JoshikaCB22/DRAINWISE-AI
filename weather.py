"""Area-level model precipitation, separate from the historical ERA5 archive."""
import json
import math
from datetime import datetime, timedelta, timezone
from threading import Lock
from urllib.parse import urlencode
from urllib.request import urlopen

from rainfall import IST, POINTS

CACHE = {}
LOCKS = {area: Lock() for area in POINTS}
UTC = timezone.utc


def download(area):
    lat, lon = POINTS[area]
    query = urlencode(dict(latitude=lat, longitude=lon, current="precipitation",
                           hourly="precipitation", forecast_hours=8, timezone="GMT"))
    with urlopen("https://api.open-meteo.com/v1/forecast?"+query, timeout=25) as response:
        return json.load(response)


def amount(mm):
    if type(mm) not in (float, int) or not math.isfinite(mm) or mm < 0:
        raise ValueError("Missing or invalid precipitation")
    return mm


def parse(payload, now):
    current, hourly = payload["current"], payload["hourly"]
    if (payload["utc_offset_seconds"] != 0 or current["interval"] != 900
            or payload["current_units"]["interval"] != "seconds"
            or any(payload[k]["precipitation"] != "mm" for k in ("current_units", "hourly_units"))):
        raise ValueError("Unexpected weather units")
    observed = datetime.strptime(current["time"], "%Y-%m-%dT%H:%M").replace(tzinfo=UTC)
    if not timedelta(0) <= now-observed < timedelta(minutes=45):
        raise ValueError("Weather timestamp outside freshness window")
    series = {}
    for raw, mm in zip(hourly["time"], hourly["precipitation"], strict=True):
        t = datetime.strptime(raw, "%Y-%m-%dT%H:%M").replace(tzinfo=UTC)
        if t in series:
            raise ValueError("Duplicate hour")
        series[t] = mm
    start = now.replace(minute=0, second=0, microsecond=0)
    forecasts = []
    for i in range(1, 7):
        end = start+timedelta(hours=i)
        forecasts.append(dict(end=end.astimezone(IST).isoformat(), mm=amount(series[end])))
    return dict(time=observed.astimezone(IST).isoformat(), mm=amount(current["precipitation"]),
                hours=forecasts, fetched=now.astimezone(IST).isoformat())


def get_weather(area):
    with LOCKS[area]:
        now = datetime.now(UTC)
        cached = CACHE.get(area)
        if cached:
            fetched, data = cached
            if (now-fetched < timedelta(minutes=5) and
                    now-datetime.fromisoformat(data["time"]) < timedelta(minutes=45)
                    and now < datetime.fromisoformat(data["hours"][0]["end"])):
                return with_expiry(data)
        data = parse(download(area), datetime.now(UTC))
        CACHE[area] = (datetime.now(UTC), data)
        return with_expiry(data)


def with_expiry(data):
    expires = min(datetime.fromisoformat(data["fetched"])+timedelta(minutes=5),
                  datetime.fromisoformat(data["time"])+timedelta(minutes=45),
                  datetime.fromisoformat(data["hours"][0]["end"]))
    return dict(data, refresh_ms=max(1000, int((expires-datetime.now(UTC)).total_seconds()*1000)))
