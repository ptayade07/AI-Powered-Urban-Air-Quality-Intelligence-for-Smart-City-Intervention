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
    return result


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    results = [analyze_zone(z) for z in ZONES]
    print(json.dumps(results, indent=2, ensure_ascii=False))
    with open("results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\nWrote {len(results)} zone results to results.json", file=sys.stderr)


if __name__ == "__main__":
    main()
