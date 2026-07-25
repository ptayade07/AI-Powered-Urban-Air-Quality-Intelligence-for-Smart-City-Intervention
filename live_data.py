"""Optional live AQI overlay via the WAQI (aqicn.org) public API.

Every live AQI API checked for this project (OpenAQ v3, WAQI, CPCB/
data.gov.in, third-party wrappers) now requires a free API token via
signup — there is no genuinely open, no-account endpoint left. This module
is the wire-up for the moment you have one; it does nothing until you do.

Get a free WAQI token (near-instant, email-based, no approval wait):
  https://aqicn.org/data-platform/token/

Then either:
  set WAQI_API_TOKEN=your-token     (PowerShell: $env:WAQI_API_TOKEN="...")
  python agent.py

Ward-level matching, not a blind city lookup
----------------------------------------------
An earlier version of this module queried WAQI's single-station
`/feed/{city}/` endpoint using just the city name — which meant every ward
in the same city got the identical one reading, silently flattening the
whole point of a "hyperlocal, ward-level" platform the moment live data was
switched on. That's fixed here: this uses WAQI's `/search/` endpoint, which
returns every station WAQI has for a city keyword along with each station's
own lat/lon, then matches each ward to its geographically NEAREST real
station (haversine distance, capped at MAX_MATCH_DISTANCE_KM). One search
call per city (cached), so ward count doesn't multiply API calls.

Honest limit this doesn't remove: if a city genuinely only has 1-2 public
WAQI stations, wards near each other will still legitimately share a
reading — that's now real station sparsity, not an artifact of a lazy
query. Every other field (traffic density, construction permits, industrial
proximity, sensitive-site counts) has no free public real-time source and
stays synthetic regardless — this is a partial, honest upgrade, not a full
swap.
"""

import json
import math
import os
import urllib.error
import urllib.parse
import urllib.request

WAQI_SEARCH_URL = "https://api.waqi.info/search/?keyword={keyword}&token={token}"
WAQI_FEED_BY_UID_URL = "https://api.waqi.info/feed/@{uid}/?token={token}"

MAX_MATCH_DISTANCE_KM = 50.0


def _get_json(url: str, timeout: float) -> dict | None:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ValueError):
        return None


def search_stations(city: str, token: str, timeout: float = 5.0) -> list[dict]:
    """Every WAQI station matching `city` as a search keyword, with its own
    lat/lon and overall AQI. Returns [] on any failure — callers must treat
    that as "no live match for this city," never raise.
    """
    payload = _get_json(WAQI_SEARCH_URL.format(keyword=urllib.parse.quote(city), token=token), timeout)
    if not payload or payload.get("status") != "ok":
        return []

    stations = []
    for entry in payload.get("data", []):
        geo = entry.get("station", {}).get("geo")
        if not geo or len(geo) != 2:
            continue
        try:
            aqi_val = round(float(entry.get("aqi")))
        except (TypeError, ValueError):
            continue  # WAQI returns "-" for stations with no current reading
        stations.append({
            "lat": geo[0],
            "lon": geo[1],
            "aqi": aqi_val,
            "name": entry.get("station", {}).get("name", city),
            "uid": entry.get("uid"),
        })
    return stations


def fetch_pm25(uid, token: str, timeout: float = 5.0) -> int | None:
    """PM2.5 isn't in /search/ results, only in a station's own /feed/ —
    a second call, but only once per UNIQUE matched station (cached by the
    caller), not once per ward.
    """
    if uid is None:
        return None
    payload = _get_json(WAQI_FEED_BY_UID_URL.format(uid=uid, token=token), timeout)
    if not payload or payload.get("status") != "ok":
        return None
    pm25 = payload.get("data", {}).get("iaqi", {}).get("pm25", {}).get("v")
    return round(pm25) if isinstance(pm25, (int, float)) else None


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def nearest_station(ward_lat: float, ward_lon: float, stations: list[dict]) -> dict | None:
    if not stations:
        return None
    best = min(stations, key=lambda s: _haversine_km(ward_lat, ward_lon, s["lat"], s["lon"]))
    dist = _haversine_km(ward_lat, ward_lon, best["lat"], best["lon"])
    if dist > MAX_MATCH_DISTANCE_KM:
        return None
    return {**best, "distance_km": round(dist, 1)}


def overlay_live_data(zones: list[dict]) -> list[dict]:
    """Mutates a copy of `zones`, overlaying live aqi/pm25 per ward, matched
    to each ward's nearest real WAQI station. No-op (all tagged 'synthetic')
    if WAQI_API_TOKEN isn't set — the default, zero-setup path.
    """
    token = os.environ.get("WAQI_API_TOKEN")
    station_cache: dict[str, list[dict]] = {}
    pm25_cache: dict[str, int | None] = {}
    updated = []

    for zone in zones:
        z = dict(zone)
        z.setdefault("data_source", "synthetic")
        if token:
            city = z["city"]
            if city not in station_cache:
                station_cache[city] = search_stations(city, token)
            match = nearest_station(z["lat"], z["lon"], station_cache[city])
            if match:
                uid = match["uid"]
                if uid not in pm25_cache:
                    pm25_cache[uid] = fetch_pm25(uid, token)
                z["aqi"] = match["aqi"]
                if pm25_cache[uid] is not None:
                    z["pm25"] = pm25_cache[uid]
                z["data_source"] = "live"
                z["live_station"] = match["name"]
                z["live_station_distance_km"] = match["distance_km"]
        updated.append(z)
    return updated
