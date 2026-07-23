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

When WAQI_API_TOKEN is set, agent.py overlays each ward's `aqi` and `pm25`
with a live reading from the nearest matching WAQI station for that city,
and tags the ward's `data_source` field as "live" instead of "synthetic".
Every other field (traffic density, construction permits, industrial
proximity, sensitive-site counts) has no free public real-time source and
stays synthetic — this is a partial, honest upgrade, not a full swap.
"""

import json
import os
import urllib.error
import urllib.parse
import urllib.request

WAQI_FEED_URL = "https://api.waqi.info/feed/{city}/?token={token}"


def fetch_live_reading(city: str, token: str, timeout: float = 5.0) -> dict | None:
    """Returns {'aqi', 'pm25', 'station', 'timestamp'} or None on any failure
    (network error, invalid token, no station data for that city) — callers
    must treat None as "fall back to synthetic," never raise on a bad token
    or a city WAQI doesn't cover.
    """
    url = WAQI_FEED_URL.format(city=urllib.parse.quote(city), token=token)
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ValueError):
        return None

    if payload.get("status") != "ok":
        return None

    data = payload.get("data", {})
    aqi = data.get("aqi")
    if not isinstance(aqi, (int, float)):
        return None

    pm25 = data.get("iaqi", {}).get("pm25", {}).get("v")
    return {
        "aqi": round(aqi),
        "pm25": round(pm25) if pm25 is not None else None,
        "station": data.get("city", {}).get("name", city),
        "timestamp": data.get("time", {}).get("s"),
    }


def overlay_live_data(zones: list[dict]) -> list[dict]:
    """Mutates a copy of `zones`, overlaying live aqi/pm25 where available.
    No-op (returns zones unchanged, all tagged 'synthetic') if
    WAQI_API_TOKEN isn't set — this is the default, zero-setup path.
    """
    token = os.environ.get("WAQI_API_TOKEN")
    updated = []
    for zone in zones:
        z = dict(zone)
        z.setdefault("data_source", "synthetic")
        if token:
            live = fetch_live_reading(z["city"], token)
            if live:
                z["aqi"] = live["aqi"]
                if live["pm25"] is not None:
                    z["pm25"] = live["pm25"]
                z["data_source"] = "live"
                z["live_station"] = live["station"]
        updated.append(z)
    return updated
