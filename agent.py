"""CLI entry point for the Urban Air Quality Intelligence pipeline.

Runs the 5-agent pipeline (see orchestrator.py) across every ward in
data.py, writes the combined ward + city output to results.json, and
prints it to the console.
"""

import json
import os
import sys

from data import CITIES, ZONES
from live_data import overlay_live_data
from orchestrator import AQIIntelligenceOrchestrator


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    zones = overlay_live_data(ZONES)
    live_count = sum(1 for z in zones if z["data_source"] == "live")

    orchestrator = AQIIntelligenceOrchestrator()
    output = orchestrator.run(zones, CITIES.keys())

    print(json.dumps(output, indent=2, ensure_ascii=False))
    with open("results.json", "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    if os.environ.get("WAQI_API_TOKEN"):
        print(f"\nLive AQI overlay: {live_count}/{len(zones)} wards matched to a real WAQI station.", file=sys.stderr)
    else:
        print(
            "\nAll wards synthetic (no WAQI_API_TOKEN set). Get a free token at "
            "https://aqicn.org/data-platform/token/ to overlay live readings.",
            file=sys.stderr,
        )
    print(
        f"Wrote {len(output['wards'])} ward results across {len(output['cities'])} cities via the "
        f"5-agent pipeline (Attribution -> Forecast -> Enforcement -> Advisory -> City Intelligence) "
        f"to results.json",
        file=sys.stderr,
    )


if __name__ == "__main__":
    main()
