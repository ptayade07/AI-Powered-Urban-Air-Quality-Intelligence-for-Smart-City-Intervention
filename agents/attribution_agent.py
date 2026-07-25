"""Geospatial Pollution Source Attribution Agent.

Owns exactly one job: given a ward's raw sensor/context data, attribute its
AQI reading to a dominant pollution source category with a confidence score
and a data-grounded rationale. Nothing about forecasting, enforcement, or
citizen messaging lives here — those are separate agents downstream.

Calls an LLM when ANTHROPIC_API_KEY is set; falls back to a transparent,
auditable rule-based scorer otherwise so the pipeline runs with zero setup.
"""

import json
import os
import sys

RECOMMENDED_SOURCES = {
    "vehicular_traffic",
    "construction_dust",
    "industrial_emissions",
    "mixed_regional_transport",
}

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


def extract_json(text: str) -> str:
    """Strip common LLM response wrapping before json.loads() sees it.

    This path was never exercised end-to-end (no ANTHROPIC_API_KEY has been
    available in any session this was built in) — json.loads() was being
    called on the raw response with no defense against the two most common
    real-world LLM habits: wrapping JSON in a ```json ... ``` fence, or
    prefacing it with a sentence of prose despite "Return ONLY valid JSON"
    in the prompt. Without this, a live LLM call could silently fall back
    to the heuristic scorer on the very first real run, indistinguishable
    from the zero-setup default path except for a buried `_note` field.
    """
    stripped = text.strip()
    if stripped.startswith("```"):
        lines = stripped.split("\n")
        lines = lines[1:]  # drop opening fence (``` or ```json)
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        elif lines and lines[-1].strip().endswith("```"):
            lines[-1] = lines[-1].rsplit("```", 1)[0]
        stripped = "\n".join(lines).strip()
    start, end = stripped.find("{"), stripped.rfind("}")
    if start != -1 and end != -1 and end > start:
        stripped = stripped[start:end + 1]
    return stripped


class SourceAttributionAgent:
    """Input: raw ward dict from data.py. Output: attribution fields."""

    def build_prompt(self, zone: dict) -> str:
        return f"""You are an urban air-quality source-attribution analyst for
an Indian city.

Ward data:
- Ward: {zone['zone']}
- Current AQI: {zone['aqi']} ({aqi_category(zone['aqi'])})
- PM2.5: {zone['pm25']} ug/m3
- Traffic density: {zone['traffic_density']}
- Active construction permits nearby: {zone['construction_permits_active']}
- Distance to nearest industrial stack: {zone['industrial_proximity_km']} km
- Wind: {zone['wind_dir']} at {zone['wind_speed_kmph']} km/h

Return ONLY valid JSON with keys:
  "top_source": one of {sorted(RECOMMENDED_SOURCES)},
  "confidence": float 0-1,
  "rationale": one sentence explaining the attribution using the data given
"""

    def call_llm(self, prompt: str) -> str | None:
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
            max_tokens=250,
            messages=[{"role": "user", "content": prompt}],
        )
        return resp.content[0].text

    def heuristic_attribution(self, zone: dict) -> dict:
        scores = {
            "vehicular_traffic": {"high": 0.6, "medium": 0.35, "low": 0.1}[zone["traffic_density"]],
            "construction_dust": min(0.9, zone["construction_permits_active"] * 0.12),
            "industrial_emissions": max(0.0, 0.9 - zone["industrial_proximity_km"] * 0.08),
        }
        top_source = max(scores, key=scores.get)
        total = sum(scores.values()) or 1.0
        confidence = round(scores[top_source] / total, 2)

        rationale_map = {
            "vehicular_traffic": f"{zone['traffic_density'].title()} traffic density is the dominant contributor "
            f"given limited industrial proximity ({zone['industrial_proximity_km']} km) and low construction "
            f"activity.",
            "construction_dust": f"{zone['construction_permits_active']} active construction permits nearby "
            f"correlate strongly with elevated PM2.5 ({zone['pm25']} ug/m3).",
            "industrial_emissions": f"Proximity to industrial stacks ({zone['industrial_proximity_km']} km) "
            f"combined with {zone['wind_dir']} wind carrying emissions toward the ward is the likely driver.",
        }

        return {
            "top_source": top_source,
            "confidence": confidence,
            "rationale": rationale_map[top_source],
        }

    def run(self, zone: dict) -> dict:
        raw = self.call_llm(self.build_prompt(zone))
        if raw:
            try:
                attribution = json.loads(extract_json(raw))
                if attribution.get("top_source") not in RECOMMENDED_SOURCES:
                    # LLM returned valid JSON but not one of the 4 categories
                    # every downstream agent's lookup tables are keyed by
                    # (RECOMMENDED_ACTION, LOCAL_PHRASES) — those .get(...)
                    # calls have their own generic fallback, but catching it
                    # here means we report *why* honestly instead of quietly
                    # degrading through two more layers of fallback.
                    attribution = self.heuristic_attribution(zone)
                    attribution["_note"] = "LLM returned an unrecognized top_source category; used heuristic fallback."
            except (json.JSONDecodeError, AttributeError):
                attribution = self.heuristic_attribution(zone)
                attribution["_note"] = "LLM output failed to parse; used heuristic fallback."
        else:
            attribution = self.heuristic_attribution(zone)

        return {
            **attribution,
            "zone": zone["zone"],
            "city": zone["city"],
            "aqi": zone["aqi"],
            "category": aqi_category(zone["aqi"]),
            "sensitive_sites": zone["sensitive_sites"],
            "language": zone["language"],
            "lat": zone["lat"],
            "lon": zone["lon"],
            "data_source": zone.get("data_source", "synthetic"),
            "live_station": zone.get("live_station"),
        }
