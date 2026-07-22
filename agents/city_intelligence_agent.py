"""Multi-City Comparative Intelligence Agent.

Owns exactly one job: given the full set of ward results for one city
(already processed by the other four agents), roll them up into a
city-level comparison record — average AQI, dominant pollution driver,
worst ward, mean attribution confidence. Runs once per city, after every
ward in that city has been through the rest of the pipeline.
"""


class CityIntelligenceAgent:
    """Input: city name + list of ward results for that city. Output: city summary."""

    def run(self, city_name: str, city_ward_results: list[dict]) -> dict:
        n = len(city_ward_results)
        avg_aqi = round(sum(r["aqi"] for r in city_ward_results) / n, 1)
        avg_confidence = round(sum(r["confidence"] for r in city_ward_results) / n, 2)

        source_counts: dict[str, int] = {}
        for r in city_ward_results:
            source_counts[r["top_source"]] = source_counts.get(r["top_source"], 0) + 1
        dominant_source = max(source_counts, key=source_counts.get)

        worst = max(city_ward_results, key=lambda r: r["aqi"])

        return {
            "city": city_name,
            "wards_monitored": n,
            "avg_aqi": avg_aqi,
            "avg_confidence": avg_confidence,
            "dominant_source": dominant_source,
            "source_breakdown": source_counts,
            "worst_ward": worst["zone"],
            "worst_ward_aqi": worst["aqi"],
        }
