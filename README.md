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

## For judges — how to run this

**Fastest path (zero setup, no Python needed):** just open `dashboard.html`
in any browser. It already has the last agent run baked in — no server, no
install, no internet required.

**To see the agent run live** (regenerates `results.json` and re-bakes
`dashboard.html` from fresh output):

```
python agent.py          # writes results.json, prints attribution/forecast/
                          # enforcement/advisory output to console
```

Or double-click `run_demo.bat` (Windows) / run `./run_demo.sh` (Mac/Linux) to
run the agent and open the dashboard in one step.

No API key is required — it runs entirely on a transparent, auditable
heuristic fallback by default. To see it reason with a live LLM instead:

```
pip install anthropic
set ANTHROPIC_API_KEY=your-key-here     # PowerShell: $env:ANTHROPIC_API_KEY="..."
python agent.py
```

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
