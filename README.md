# Urban Air Quality Intelligence — Ward Agent (1-hour prototype)

Problem Statement #5 (ET AI Hackathon 2026): AI-Powered Urban Air Quality
Intelligence for Smart City Intervention.

## What this builds

A narrow, demoable slice of the full platform: two of the five suggested
feature ideas, done end-to-end instead of five done halfway.

1. **Geospatial Pollution Source Attribution** — for each ward, attributes
   the AQI reading to a dominant source (vehicular traffic, construction
   dust, industrial emissions, or mixed/regional) with a confidence score
   and a data-grounded rationale.
2. **Citizen Health Risk Advisory** — generates a plain-language advisory
   per ward, in English and the local regional language, factoring in
   sensitive-site density (schools, hospitals, elderly homes).

## Architecture

```
data.py            synthetic ward dataset (AQI, PM2.5, traffic, permits,
                    industrial proximity, wind, sensitive sites)
      |
      v
agent.py            build_prompt() -> LLM (Anthropic API, if ANTHROPIC_API_KEY
                    is set) OR heuristic_attribution() fallback (transparent
                    rule-based scoring so the demo runs with zero setup)
      |
      v
results.json         per-ward: top_source, confidence, rationale,
                    advisory_en, advisory_local
      |
      v
dashboard.html       AQI severity chart, source-attribution cards,
                    accessible data table (light/dark mode)
```

In production, `data.py` would be replaced by live CAAQMS station feeds,
traffic APIs, municipal construction-permit registries, and industrial
stack registries — exactly the inputs named in the problem statement. The
agent and dashboard layers are already source-agnostic.

## Run it

```
pip install anthropic   # optional — only needed for live LLM calls
python agent.py          # writes results.json, prints to console
```

Without `ANTHROPIC_API_KEY` set, it runs entirely on the heuristic fallback
— useful for offline demos and judged environments with no network/API
access.

## Why this scope for a 1-hour build

Full satellite ingestion, atmospheric dispersion modelling, and live
CAAQMS integration are multi-week efforts. This prototype proves the
*intelligence layer* the problem statement is actually about — turning
fused, disparate signals into an attributed, actionable, citizen-facing
output — on realistic synthetic data, in a form a judge can see and click
through in under a minute.

## Next steps if extending

- Swap `data.py` for a live CAAQMS + traffic API + municipal open-data feed
- Add the 24-72h hyperlocal forecasting agent (next most valuable slice)
- Add enforcement-intelligence agent (source attribution -> prioritised
  inspection queue) — reuses the same `results.json` shape
