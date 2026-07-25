# Urban Air Quality Intelligence — Multi-City Prototype

Problem Statement #5 (ET AI Hackathon 2026): AI-Powered Urban Air Quality
Intelligence for Smart City Intervention.

## What this builds

All five suggested feature ideas, each as a working slice, across 6 cities
(Bengaluru, Chennai, Delhi, Mumbai, Kolkata, Hyderabad):

1. **Geospatial Pollution Source Attribution** — per-ward source attribution
   (vehicular traffic / construction dust / industrial emissions / mixed)
   with confidence score and rationale, plotted on a real lat/lon ward map.
2. **Hyperlocal 24h AQI Forecasting** — a real simplified Gaussian plume
   dispersion model (Pasquill-Gifford stability classes, Briggs urban
   dispersion coefficients), not a hand-tuned curve. Calibrated and checked
   against ~3,000 real CPCB station-days per city — see "Validation" below.
3. **Enforcement Priority Queue** — ranks every monitored ward nationwide by
   severity × attribution confidence × sensitive-population density, with a
   specific recommended action per source type.
4. **Multi-City Comparative Intelligence** — city-level aggregates (avg AQI,
   dominant source, worst ward) across all 6 cities.
5. **Citizen Health Risk Advisory System** — forecast-peak-aware risk
   messaging, rendered for 3 real channels (mobile push, public display,
   IVR call script), in English + the city's regional language: Kannada,
   Tamil, Hindi, Marathi, Bengali, or Telugu.

## Architecture: a real 5-agent pipeline

See `architecture.html` for the full visual diagram. This isn't one script
with helper functions — it's 5 separately-defined agents, each with a single
responsibility and a narrow input/output contract, coordinated by an
explicit orchestrator:

```
agents/attribution_agent.py    SourceAttributionAgent
                                in: raw ward dict -> out: top_source, confidence, rationale
                                (calls an LLM if ANTHROPIC_API_KEY is set, else a rule-based scorer)

agents/forecast_agent.py       ForecastAgent
                                in: raw ward dict + attributed top_source
                                -> out: forecast_24h, forecast_peak(+hour)
                                Real Gaussian dispersion physics — see "Forecast model" below.

agents/enforcement_agent.py    EnforcementAgent
                                in: attribution output -> out: priority_score, recommended_action

agents/advisory_agent.py       CitizenAdvisoryAgent
                                in: attribution + forecast output -> out: advisory_en/local,
                                    citizen_channels (mobile push / public display / IVR script)

agents/city_intelligence_agent.py  CityIntelligenceAgent
                                in: all ward results for one city -> out: city-level comparison

orchestrator.py                AQIIntelligenceOrchestrator — runs the 4 per-ward agents in
                                sequence for every ward, ranks the combined output, then runs
                                CityIntelligenceAgent once per city
```

```
data.py (CITIES: 6 cities, 20 wards)
      |
      v
live_data.py  --  optional live AQI overlay if WAQI_API_TOKEN is set (see "Live data" below)
      |
      v
orchestrator.py  ->  results.json  { "wards": [...], "cities": [...] }
      |
      v
dashboard.html
  - Ward-level detail (Bengaluru): geospatial map, severity bars, forecast
    sparklines, advisory cards
  - All-city: enforcement queue, city comparison, multi-channel advisory
    cards, full data table
```

Downstream agents only ever consume fields upstream agents produced.
`ForecastAgent` is the one deliberate exception to "only the immediate
predecessor's output": it needs `SourceAttributionAgent`'s `top_source` to
pick the right emission profile — a real Gaussian dispersion calculation
can't proceed without knowing what's actually being emitted. Honest caveat:
each hop is an in-process call, not agents deployed as independent
services — a sequential pipeline multi-agent architecture, not autonomous
agents negotiating with each other. Only `SourceAttributionAgent` currently
calls an LLM.

## Forecast model: real physics, honestly limited

`agents/forecast_agent.py` computes each hour's concentration as:

```
forecast(h) = background + local_share * [E(h) / D(h)^w] / [E(0) / D(0)^w]
```

- **D(h)** — an actual Gaussian plume dispersion term. Hourly wind speed
  (simplified diurnal cycle) drives a Pasquill-Gifford atmospheric stability
  class (A=unstable...F=stable), which sets Briggs urban dispersion
  coefficients (sigma_y, sigma_z) at the ward's real distance from its
  attributed source, capped at a representative mixing height.
- **E(h)** — literature-typical diurnal emission profiles per source
  category (bimodal traffic rush, daytime-only construction, flat
  continuous industrial).
- **w** — how much dispersion vs. emission drives the shape, derived from
  the ward's own wind speed (calm = dispersion-dominated / inversion-prone,
  breezy = emission-timing-dominated). A real meteorological distinction,
  not a per-city lookup.
- **background/local_share** — splits the current reading into persistent
  regional pollution and the locally-dispersing increment, so dispersion
  swings can't collapse the forecast to implausible near-zero readings.

## Validation: what was actually checked, and what wasn't

`validate_forecast.py` compares this model's average normalized 24h shape
against `real_diurnal_reference.json` — real average diurnal shapes and
persistence-baseline RMSE, derived from ~3,000 sampled complete station-days
per city (2017-2023) from the public
[Vonter/india-cpcb-aqi](https://github.com/Vonter/india-cpcb-aqi) CPCB
dataset. Run it:

```
python validate_forecast.py
```

**What this proves:** whether the model's rise-and-fall pattern resembles
reality. Current result: shape correlation is **0.6-0.8 for Chennai, Delhi,
and Kolkata**, but **weak or negative for Bengaluru, Mumbai, and
Hyderabad**. The dispersion-weight formula was calibrated (grid search) to
maximize the average across all 6 — the honest result is that a single
global wind-to-weight relationship cannot capture 6 climatically different
Indian metros with 3 tunable constants. That's reported, not tuned away or
hidden — a production version needs per-region calibration against local
historical data.

**What this does NOT prove:** point-forecast accuracy. Our synthetic wards'
wind/traffic/construction inputs aren't matched to any specific real day —
there is no ground truth to compute a real forecast error against. The
persistence-baseline RMSE column in `validate_forecast.py`'s output is a
genuine real-world number (how much a naive "tomorrow = today" forecast
misses by, on real CPCB data) — useful context for how hard this problem
actually is, not a benchmark our model has been scored against.

## Live data: wired up, blocked on a free key

Every live AQI API checked for this project — OpenAQ v3, WAQI, CPCB/
data.gov.in, third-party wrappers — now requires a free signup token; none
have a genuinely open, no-account endpoint left. `live_data.py` is the
integration, ready to go:

```
# get a free token (near-instant, email-based): https://aqicn.org/data-platform/token/
set WAQI_API_TOKEN=your-token-here      # PowerShell: $env:WAQI_API_TOKEN="..."
python agent.py
```

With the token set, each ward's `aqi`/`pm25` overlay with a real WAQI
station reading where one matches, tagged `data_source: "live"` in
`results.json` (vs. `"synthetic"` by default). Traffic density, construction
permits, industrial proximity, and sensitive-site counts have no free public
real-time source and stay synthetic regardless — this is a partial, honest
upgrade path, not a full swap. Without a token (the default), everything
runs exactly as before: zero setup, fully synthetic, no network calls.

Satellite/land-use ingestion (NASA FIRMS thermal anomalies, Sentinel Hub)
hits the identical wall — both require a free account (a MAP_KEY / OAuth
credential) that only the account holder can generate. Not wired in for the
same reason: nothing to test against without a key, and no key can be
obtained without a human doing the signup.

## For judges — how to run this

**Fastest path (zero setup, no Python needed):** just open `dashboard.html`
in any browser. It already has the last agent run baked in — no server, no
install, no internet required.

**To see the agent run live** (regenerates `results.json` and re-bakes
`dashboard.html` from fresh output):

```
python agent.py          # writes results.json, prints attribution/forecast/
                          # enforcement/advisory output to console
python validate_forecast.py   # compares the forecast model's shape to real CPCB data
python -m unittest test_pipeline -v   # 50 tests: stability classes, dispersion
                                       # math, enforcement scoring, LLM-response
                                       # parsing (incl. markdown-fenced JSON),
                                       # station matching, full pipeline smoke test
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

- Traffic density, construction permits, industrial proximity, and
  sensitive-site counts are synthetic — no free public real-time source
  exists for any of them
- AQI/PM2.5 are synthetic by default; real with a free WAQI token (see
  "Live data" above) — but that's the only field with a real-data path
- No satellite imagery / land-use ingestion (blocked on the same
  signup-required wall — see "Live data")
- 6 of the ~12-15 major Indian regional languages are covered, not all
- Forecast shape validated against real CPCB data for 6 cities — 3 of them
  fit well (r 0.6-0.8), 3 don't (weak/negative) — see "Validation" above
- No point-forecast accuracy claim exists or can exist without matching
  real meteorological inputs to real station-days, which needs the same
  live-data access as above

## Next steps if extending

- Get free WAQI/CPCB/NASA FIRMS keys and flip on the paths already wired
  in `live_data.py`
- Replace the single global dispersion-weight constant with per-region
  calibration (the validation harness already shows exactly where it's
  needed: Bengaluru, Mumbai, Hyderabad)
- Expand regional-language coverage to the remaining major languages
- Add satellite thermal-anomaly ingestion for source attribution once a
  Sentinel Hub / NASA FIRMS credential is available
