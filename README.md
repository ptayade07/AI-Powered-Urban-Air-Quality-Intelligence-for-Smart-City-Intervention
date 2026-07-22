# Urban Air Quality Intelligence — Multi-City Prototype

Problem Statement #5 (ET AI Hackathon 2026): AI-Powered Urban Air Quality
Intelligence for Smart City Intervention.

## What this builds

All five suggested feature ideas, each as a working (if simplified) slice —
not a full production platform, but every stated capability demonstrated
end-to-end on realistic synthetic data across 3 cities (Bengaluru, Chennai,
Delhi):

1. **Geospatial Pollution Source Attribution** — per-ward source attribution
   (vehicular traffic / construction dust / industrial emissions / mixed)
   with confidence score and rationale, plotted on a real lat/lon ward map.
2. **Hyperlocal 24h AQI Forecasting** — diurnal-loading heuristic model
   (rush-hour peaks, wind-driven dispersion, night-time inversion bump near
   industrial sources) per ward. Prototype stand-in for true dispersion
   modelling.
3. **Enforcement Priority Queue** — ranks every monitored ward nationwide by
   severity × attribution confidence × sensitive-population density, with a
   specific recommended action per source type.
4. **Multi-City Comparative Intelligence** — city-level aggregates (avg AQI,
   dominant source, worst ward) across Bengaluru/Chennai/Delhi, so an
   administrator can see how their city's profile compares.
5. **Citizen Health Risk Advisory System** — forecast-peak-aware risk
   messaging, rendered for 3 real channels (mobile push, public display,
   IVR call script), in English + the city's regional language (Kannada /
   Tamil / Hindi).

## Architecture

See `architecture.html` for the full visual diagram. Summary:

```
data.py (CITIES: Bengaluru/Chennai/Delhi wards)
      |
      v
agent.py
  - analyze_zone()        -> LLM (if ANTHROPIC_API_KEY set) or heuristic_attribution()
  - forecast_zone()        -> 24h diurnal AQI curve
  - enforcement_priority() -> priority score + recommended action
  - multi_channel_advisory() -> mobile/public-display/IVR text, peak-aware
  - city_summary()          -> per-city aggregate + dominant source
      |
      v
results.json  { "wards": [...per-ward...], "cities": [...per-city...] }
      |
      v
dashboard.html
  - Ward-level detail (Bengaluru): geospatial map, severity bars, forecast
    sparklines, advisory cards
  - All-city: enforcement queue, city comparison, multi-channel advisory
    cards, full data table
```

In production, `data.py` would be replaced by live CAAQMS station feeds,
traffic APIs, municipal construction-permit registries, and industrial
stack registries. The agent and dashboard layers are already source-agnostic
— swapping the data source doesn't require touching the intelligence or
presentation layers.

## Run it

```
pip install anthropic   # optional — only needed for live LLM calls
python agent.py          # writes results.json, prints to console
```

Without `ANTHROPIC_API_KEY` set, it runs entirely on the heuristic fallback
— useful for offline demos and judged environments with no network/API
access.

## What's still a simplification

- All input data is synthetic (no live CAAQMS/traffic/permit feeds)
- Forecast is a diurnal heuristic, not real atmospheric dispersion modelling
- No satellite imagery / land-use ingestion
- Only 1 language per city demoed (of the 12 the problem statement names)
- No accuracy validation against ground truth — can't be, on synthetic data

## Next steps if extending

- Swap `data.py` for a live CAAQMS + traffic API + municipal open-data feed
- Replace the diurnal heuristic with a real dispersion model (e.g. Gaussian
  plume) driven by an actual meteorological forecast API
- Add satellite thermal-anomaly ingestion for source attribution
- Expand regional-language coverage beyond one language per city
