"""Validate ForecastAgent's diurnal SHAPE against real CPCB station data.

What this does and does not prove
----------------------------------
This compares the average normalized 24h shape our ForecastAgent produces
per city against the average normalized 24h shape actually observed in real
CPCB hourly AQI data for that city (real_diurnal_reference.json, derived
from https://github.com/Vonter/india-cpcb-aqi — public CPCB data, ~3,000
sampled complete station-days per city, 2017-2023).

This is a SHAPE-plausibility check: does our model's rise-and-fall pattern
resemble reality, via Pearson correlation and normalized RMSE. It is NOT a
point-forecast accuracy validation — our synthetic wards' wind speed,
traffic density, and construction activity are illustrative inputs, not
matched to any specific real day, so there is no ground truth to compute a
real point-forecast error against. Doing that honestly would require live
meteorological inputs paired with live station readings (see README's
"path to production" — this is the ANTHROPIC_API_KEY-shaped gap, but for
weather/AQI data instead of an LLM).

To regenerate real_diurnal_reference.json from scratch: download
https://github.com/Vonter/india-cpcb-aqi/raw/refs/heads/main/data/cpcb-aqi.csv.gz,
filter to complete (all 24 hours present, 0-500 AQI) station-days for the
target city, average each day's hour/day-mean ratio across a sample, and
also compute the persistence-baseline RMSE (predicting hour 0 for the rest
of the day) as a real-world benchmark for how hard 24h AQI forecasting
actually is.
"""

import json
import statistics
import sys

from data import ZONES
from agents.attribution_agent import SourceAttributionAgent
from agents.forecast_agent import ForecastAgent


def pearson(a: list[float], b: list[float]) -> float:
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    cov = sum((a[i] - ma) * (b[i] - mb) for i in range(n))
    va = sum((x - ma) ** 2 for x in a) ** 0.5
    vb = sum((x - mb) ** 2 for x in b) ** 0.5
    return cov / (va * vb) if va > 0 and vb > 0 else 0.0


def rmse(a: list[float], b: list[float]) -> float:
    return (sum((a[i] - b[i]) ** 2 for i in range(len(a))) / len(a)) ** 0.5


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    with open("real_diurnal_reference.json", encoding="utf-8") as f:
        real = json.load(f)

    attribution_agent = SourceAttributionAgent()
    forecast_agent = ForecastAgent()

    # real_diurnal_reference.json only covers the 3 cities it was derived
    # for (Bengaluru/Chennai/Delhi) — regenerating it for every city data.py
    # adds is future work (see module docstring for how), so cities without
    # a reference shape are skipped here rather than silently mismatched.
    by_city: dict[str, list[list[float]]] = {c: [] for c in real}
    skipped = set()
    for zone in ZONES:
        if zone["city"] not in by_city:
            skipped.add(zone["city"])
            continue
        top_source = attribution_agent.heuristic_attribution(zone)["top_source"]
        curve = forecast_agent.run(zone, top_source=top_source)["forecast_24h"]
        mean = sum(curve) / 24
        by_city[zone["city"]].append([v / mean for v in curve])
    if skipped:
        print(f"(skipping {', '.join(sorted(skipped))} — no real-data reference shape yet)\n")

    print(f"{'City':<12} {'r (shape corr)':<16} {'norm. RMSE':<12} {'persistence RMSE (real, AQI pts)':<32}")
    print("-" * 75)
    correlations = []
    for city, curves in by_city.items():
        model_shape = [statistics.mean(c[h] for c in curves) for h in range(24)]
        real_shape = real[city]["avg_normalized_diurnal_shape"]
        r = pearson(model_shape, real_shape)
        err = rmse(model_shape, real_shape)
        correlations.append(r)
        print(f"{city:<12} {r:<16.3f} {err:<12.3f} {real[city]['persistence_baseline_rmse_aqi_points']:<32.2f}")

    print("-" * 75)
    print(f"Mean shape correlation across cities: {statistics.mean(correlations):.3f}")
    print(
        "\nReminder: this validates SHAPE plausibility against real historical CPCB\n"
        "data, not point-forecast accuracy. The persistence-baseline RMSE column is\n"
        "a genuine real-world number (CPCB data) showing how much a naive 'tomorrow\n"
        "= today' forecast misses by — useful context for how hard this problem is,\n"
        "not a benchmark our own model has been scored against."
    )


if __name__ == "__main__":
    main()
