"""Orchestrator for the Urban Air Quality Intelligence multi-agent pipeline.

Coordinates 5 specialized agents per ward, then a 6th pass across cities:

  SourceAttributionAgent -> ForecastAgent -> EnforcementAgent -> CitizenAdvisoryAgent
                                                                        |
                                                    (all wards done) -> CityIntelligenceAgent

Each agent has a single responsibility and a narrow input/output contract.
ForecastAgent is the one deliberate exception to "each agent only sees raw
ward data or its immediate predecessor's output": it needs Attribution's
top_source to select the right emission profile, since a real Gaussian
dispersion calculation can't proceed without knowing what's actually being
emitted. That's a genuine physical dependency, not an architectural
shortcut — Enforcement and Advisory still only ever consume upstream
agents' output fields, never raw ward data directly.
"""

from agents import (
    SourceAttributionAgent,
    ForecastAgent,
    EnforcementAgent,
    CitizenAdvisoryAgent,
    CityIntelligenceAgent,
)


class AQIIntelligenceOrchestrator:
    def __init__(self):
        self.attribution_agent = SourceAttributionAgent()
        self.forecast_agent = ForecastAgent()
        self.enforcement_agent = EnforcementAgent()
        self.advisory_agent = CitizenAdvisoryAgent()
        self.city_agent = CityIntelligenceAgent()

    def run_ward(self, zone: dict) -> dict:
        context = self.attribution_agent.run(zone)
        # ForecastAgent needs the attributed source category to pick the
        # right emission profile (traffic vs. construction vs. continuous
        # industrial) — real dispersion physics can't skip that dependency.
        context.update(self.forecast_agent.run(zone, top_source=context["top_source"]))
        context.update(self.enforcement_agent.run(context))
        context.update(self.advisory_agent.run(context))
        return context

    def run(self, zones: list[dict], city_names) -> dict:
        wards = [self.run_ward(z) for z in zones]

        wards.sort(key=lambda w: w["priority_score"], reverse=True)
        for i, w in enumerate(wards, start=1):
            w["priority_rank"] = i

        cities = [
            self.city_agent.run(name, [w for w in wards if w["city"] == name])
            for name in city_names
        ]
        cities.sort(key=lambda c: c["avg_aqi"], reverse=True)

        return {"wards": wards, "cities": cities}
