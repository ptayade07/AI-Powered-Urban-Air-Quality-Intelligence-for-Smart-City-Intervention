"""CLI entry point for the Urban Air Quality Intelligence pipeline.

Runs the 5-agent pipeline (see orchestrator.py) across every ward in
data.py, writes the combined ward + city output to results.json, and
prints it to the console.
"""

import json
import sys

from data import CITIES, ZONES
from orchestrator import AQIIntelligenceOrchestrator


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    orchestrator = AQIIntelligenceOrchestrator()
    output = orchestrator.run(ZONES, CITIES.keys())

    print(json.dumps(output, indent=2, ensure_ascii=False))
    with open("results.json", "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    print(
        f"\nWrote {len(output['wards'])} ward results across {len(output['cities'])} cities via the "
        f"5-agent pipeline (Attribution -> Forecast -> Enforcement -> Advisory -> City Intelligence) "
        f"to results.json",
        file=sys.stderr,
    )


if __name__ == "__main__":
    main()
