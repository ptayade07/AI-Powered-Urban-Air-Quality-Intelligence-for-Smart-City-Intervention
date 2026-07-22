"""Enforcement Intelligence & Prioritisation Agent.

Owns exactly one job: given a ward's attribution result (severity, source,
confidence, sensitive-site density), rank it for inspector deployment and
name a specific recommended action. Doesn't know or care how the attribution
or forecast were produced — it only consumes their output fields, which is
what makes this a genuinely separate agent rather than an inline step.
"""

RECOMMENDED_ACTION = {
    "vehicular_traffic": "Deploy roadside emission checks; evaluate time-boxed diesel-fleet restriction.",
    "construction_dust": "Inspect active construction permits for dust-suppression (water spraying, barricading) compliance.",
    "industrial_emissions": "Audit stack emissions against consented limits; verify continuous emission monitor uptime.",
    "mixed_regional_transport": "Multi-source investigation; correlate with neighbouring ward readings before action.",
}

SEVERITY_WEIGHT = {
    "Good": 1, "Satisfactory": 2, "Moderate": 3,
    "Poor": 4, "Very Poor": 5, "Severe": 6,
}


class EnforcementAgent:
    """Input: attribution-agent output for one ward. Output: priority fields."""

    def run(self, ward_context: dict) -> dict:
        sensitive = ward_context["sensitive_sites"]
        population_weight = 1 + 0.15 * (sensitive["schools"] + sensitive["hospitals"] + sensitive["elderly_homes"])
        severity_weight = SEVERITY_WEIGHT.get(ward_context["category"], 3)
        score = round(severity_weight * ward_context["confidence"] * population_weight, 2)
        return {
            "priority_score": score,
            "recommended_action": RECOMMENDED_ACTION.get(ward_context["top_source"], "Investigate further."),
        }
