"""Orchestrator for the Urban Air Quality Intelligence multi-agent pipeline.

Coordinates 5 specialized agents per ward, then a 6th pass across cities:

  SourceAttributionAgent -> ForecastAgent -> EnforcementAgent -> CitizenAdvisoryAgent
                                                                        |
                                                    (all wards done) -> CityIntelligenceAgent

Each agent has a single responsibility and a narrow input/output contract —
downstream agents consume only the fields upstream agents produce, they
don't reach back into raw ward data they don't own. This is a sequential
pipeline multi-agent architecture: agents are separately testable and
independently swappable (e.g. ForecastAgent could be replaced by a real
dispersion model without touching the other four), which is the property
that matters, even though each hop here is in-process rather than a network
call between independently deployed services.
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
        context.update(self.forecast_agent.run(zone))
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
