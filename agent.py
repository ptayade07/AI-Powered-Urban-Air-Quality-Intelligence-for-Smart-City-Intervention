"""
AQI Source Attribution + Citizen Advisory Agent.

For each ward/zone, the agent:
 1. Attributes the AQI reading to a likely dominant pollution source category,
    with a confidence score and a short rationale (mirrors the "Geospatial
    Pollution Source Attribution Engine" concept from the problem statement).
 2. Generates a plain-language, ward-level citizen health advisory, tailored
    to local sensitive populations, in English + the ward's regional language
    (mirrors "Citizen Health Risk Advisory System").

Uses the Anthropic API when ANTHROPIC_API_KEY is set; otherwise falls back to
a transparent rule-based heuristic so the demo runs with zero setup.
"""

import json
import os
import sys

from data import ZONES

AQI_CATEGORY_BANDS = [
    (0, 50, "Good"),
    (51, 100, "Satisfactory"),
    (101, 150, "Moderate"),
    (151, 200, "Poor"),
    (201, 300, "Very Poor"),
    (301, 500, "Severe"),
]


def aqi_category(aqi: int) -> str:
    for lo, hi, label in AQI_CATEGORY_BANDS:
        if lo <= aqi <= hi:
            return label
    return "Severe"


def build_prompt(zone: dict) -> str:
    return f"""You are an urban air-quality source-attribution and public-health
advisory analyst for an Indian city.

Ward data:
- Ward: {zone['zone']}
- Current AQI: {zone['aqi']} ({aqi_category(zone['aqi'])})
- PM2.5: {zone['pm25']} ug/m3
- Traffic density: {zone['traffic_density']}
- Active construction permits nearby: {zone['construction_permits_active']}
- Distance to nearest industrial stack: {zone['industrial_proximity_km']} km
- Wind: {zone['wind_dir']} at {zone['wind_speed_kmph']} km/h
- Sensitive sites in ward: {zone['sensitive_sites']}

Return ONLY valid JSON with keys:
  "top_source": one of ["vehicular_traffic","construction_dust","industrial_emissions","mixed_regional_transport"],
  "confidence": float 0-1,
  "rationale": one sentence explaining the attribution using the data given,
  "advisory_en": a 2-sentence plain-language health advisory for residents in English,
  "advisory_local": the same advisory translated to {zone['language']}
"""


def call_llm(prompt: str) -> str | None:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return None
    try:
        import anthropic
    except ImportError:
        print("anthropic package not installed; run: pip install anthropic", file=sys.stderr)
        return None
    client = anthropic.Anthropic(api_key=api_key)
    resp = client.messages.create(
        model="claude-sonnet-5",
        max_tokens=400,
        messages=[{"role": "user", "content": prompt}],
    )
    return resp.content[0].text


# --- Heuristic fallback (no API key needed) ---------------------------------

LOCAL_PHRASES = {
    "Kannada": {
        "vehicular_traffic": "ವಾಹನ ದಟ್ಟಣೆಯಿಂದಾಗಿ ಗಾಳಿಯ ಗುಣಮಟ್ಟ ಕಳಪೆಯಾಗಿದೆ. ಹೊರಾಂಗಣ ಚಟುವಟಿಕೆಗಳನ್ನು ಕಡಿಮೆ ಮಾಡಿ.",
        "construction_dust": "ನಿರ್ಮಾಣ ಧೂಳಿನಿಂದಾಗಿ ಗಾಳಿಯ ಗುಣಮಟ್ಟ ಹದಗೆಟ್ಟಿದೆ. ಮಾಸ್ಕ್ ಧರಿಸಿ ಮತ್ತು ಕಿಟಕಿಗಳನ್ನು ಮುಚ್ಚಿ.",
        "industrial_emissions": "ಕೈಗಾರಿಕಾ ಹೊರಸೂಸುವಿಕೆಯಿಂದಾಗಿ ಗಾಳಿ ವಿಷಪೂರಿತವಾಗಿದೆ. ಸೂಕ್ಷ್ಮ ಗುಂಪುಗಳು ಹೊರಗೆ ಹೋಗುವುದನ್ನು ತಪ್ಪಿಸಿ.",
        "mixed_regional_transport": "ಪ್ರಾದೇಶಿಕ ಮಾಲಿನ್ಯ ಮತ್ತು ಸ್ಥಳೀಯ ಮೂಲಗಳ ಮಿಶ್ರಣದಿಂದ ಗಾಳಿ ಕಳಪೆಯಾಗಿದೆ. ಎಚ್ಚರಿಕೆಯಿಂದಿರಿ.",
    }
}


def heuristic_attribution(zone: dict) -> dict:
    scores = {
        "vehicular_traffic": {"high": 0.6, "medium": 0.35, "low": 0.1}[zone["traffic_density"]],
        "construction_dust": min(0.9, zone["construction_permits_active"] * 0.12),
        "industrial_emissions": max(0.0, 0.9 - zone["industrial_proximity_km"] * 0.08),
    }
    top_source = max(scores, key=scores.get)
    total = sum(scores.values()) or 1.0
    confidence = round(scores[top_source] / total, 2)

    rationale_map = {
        "vehicular_traffic": f"{zone['traffic_density'].title()} traffic density is the dominant contributor given "
        f"limited industrial proximity ({zone['industrial_proximity_km']} km) and low construction activity.",
        "construction_dust": f"{zone['construction_permits_active']} active construction permits nearby correlate "
        f"strongly with elevated PM2.5 ({zone['pm25']} ug/m3).",
        "industrial_emissions": f"Proximity to industrial stacks ({zone['industrial_proximity_km']} km) combined "
        f"with {zone['wind_dir']} wind carrying emissions toward the ward is the likely driver.",
    }

    advisory_en = (
        f"Air quality in {zone['zone']} is '{aqi_category(zone['aqi'])}' (AQI {zone['aqi']}), "
        f"driven mainly by {top_source.replace('_', ' ')}. "
        + (
            "Sensitive groups (children, elderly, respiratory patients) should avoid outdoor exposure and use masks outdoors."
            if zone["aqi"] > 150
            else "General population can continue normal activity; sensitive groups should monitor symptoms."
        )
    )
    advisory_local = LOCAL_PHRASES.get(zone["language"], {}).get(top_source, advisory_en)

    return {
        "top_source": top_source,
        "confidence": confidence,
        "rationale": rationale_map[top_source],
        "advisory_en": advisory_en,
        "advisory_local": advisory_local,
    }


def analyze_zone(zone: dict) -> dict:
    prompt = build_prompt(zone)
    raw = call_llm(prompt)
    if raw:
        try:
            result = json.loads(raw)
        except json.JSONDecodeError:
            result = heuristic_attribution(zone)
            result["_note"] = "LLM output failed to parse; used heuristic fallback."
    else:
        result = heuristic_attribution(zone)
    result["zone"] = zone["zone"]
    result["aqi"] = zone["aqi"]
    result["category"] = aqi_category(zone["aqi"])
    result["sensitive_sites"] = zone["sensitive_sites"]
    result["lat"] = zone["lat"]
    result["lon"] = zone["lon"]
    return result


# --- 24h hyperlocal forecast (heuristic diurnal model) -----------------------
# Prototype stand-in for the real thing: meteorological-forecast-driven
# atmospheric dispersion modelling. This uses a typical Indian urban diurnal
# loading curve (morning + evening rush, boundary-layer collapse at night)
# scaled by each ward's wind speed (more wind -> more dispersion -> flatter
# curve) and a night-time "inversion bump" for wards close to industrial
# stacks, where emissions get trapped near the surface after dark.

DIURNAL_MULTIPLIER = [
    1.15, 1.10, 1.05, 1.00, 0.95, 0.90,   # 00:00-05:00 settling from previous evening
    0.95, 1.20, 1.45, 1.35, 1.15, 1.00,   # 06:00-11:00 morning rush peak ~08:00
    0.90, 0.85, 0.90, 1.00, 1.15, 1.35,   # 12:00-17:00 midday dip, evening rush building
    1.50, 1.40, 1.25, 1.15, 1.10, 1.15,   # 18:00-23:00 evening rush peak ~18:00, slow decay
]


def forecast_zone(zone: dict, hours: int = 24) -> list[float]:
    dispersion = max(0.55, 1.0 - zone["wind_speed_kmph"] * 0.03)
    inversion_bump = max(0.0, 0.35 - zone["industrial_proximity_km"] * 0.06)
    curve = []
    for h in range(hours):
        mult = DIURNAL_MULTIPLIER[h % 24]
        night = h % 24 in (0, 1, 2, 3, 22, 23)
        night_add = inversion_bump if night else 0.0
        adjusted = 1.0 + (mult - 1.0) * dispersion + night_add
        curve.append(round(zone["aqi"] * adjusted))
    return curve


# --- Enforcement priority queue ----------------------------------------------
# Ranks wards for inspector deployment: severity x source confidence x
# population sensitivity. Real version would add live inspector headcount
# and travel-time constraints.

RECOMMENDED_ACTION = {
    "vehicular_traffic": "Deploy roadside emission checks; evaluate time-boxed diesel-fleet restriction.",
    "construction_dust": "Inspect active construction permits for dust-suppression (water spraying, barricading) compliance.",
    "industrial_emissions": "Audit stack emissions against consented limits; verify continuous emission monitor uptime.",
    "mixed_regional_transport": "Multi-source investigation; correlate with neighbouring ward readings before action.",
}

SEVERITY_WEIGHT = {
    "Good": 1, "Satisfactory": 2, "Moderate": 3,
    "Poor": 4, "Very Poor": 5, "Severe": 6,
}


def enforcement_priority(result: dict) -> dict:
    sensitive = result["sensitive_sites"]
    population_weight = 1 + 0.15 * (sensitive["schools"] + sensitive["hospitals"] + sensitive["elderly_homes"])
    severity_weight = SEVERITY_WEIGHT.get(result["category"], 3)
    score = round(severity_weight * result["confidence"] * population_weight, 2)
    return {
        "priority_score": score,
        "recommended_action": RECOMMENDED_ACTION.get(result["top_source"], "Investigate further."),
    }


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    results = [analyze_zone(z) for z in ZONES]
    zone_by_name = {z["zone"]: z for z in ZONES}

    for r in results:
        r["forecast_24h"] = forecast_zone(zone_by_name[r["zone"]])
        r.update(enforcement_priority(r))

    results.sort(key=lambda r: r["priority_score"], reverse=True)
    for i, r in enumerate(results, start=1):
        r["priority_rank"] = i

    print(json.dumps(results, indent=2, ensure_ascii=False))
    with open("results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\nWrote {len(results)} zone results (with forecast + enforcement priority) to results.json", file=sys.stderr)


if __name__ == "__main__":
    main()
