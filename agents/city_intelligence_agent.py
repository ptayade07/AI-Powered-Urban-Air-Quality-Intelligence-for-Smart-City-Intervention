"""Multi-City Comparative Intelligence Agent.

Owns exactly one job: given the full set of ward results for one city
(already processed by the other four agents), roll them up into a
city-level comparison record — average AQI, dominant pollution driver,
worst ward, mean attribution confidence. Runs once per city, after every
ward in that city has been through the rest of the pipeline.

Sample-size honesty: data.py has 6 wards for Bengaluru but only 2 each for
Mumbai/Kolkata/Hyderabad. A "dominant_source" computed from 2 wards is a
much weaker statistical claim than one from 6, but both were being
presented on the dashboard with identical visual confidence. sample_note
surfaces that difference explicitly rather than letting the UI imply every
city's aggregate rests on equally solid ground.
"""

# Below this many wards, a "dominant source" is really just "whichever of
# 2 wards happened to be worse" — not a real statistical claim. Chosen
# because 3 is the smallest n where "dominant" (a plurality among more than
# a coin flip) starts to mean something; not derived from any formal test.
THIN_SAMPLE_THRESHOLD = 3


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

        is_thin_sample = n < THIN_SAMPLE_THRESHOLD
        sample_note = (
            f"Based on only {n} monitored ward{'s' if n != 1 else ''} — treat 'dominant source' and "
            f"'avg AQI' as indicative, not statistically robust."
            if is_thin_sample
            else None
        )

        return {
            "city": city_name,
            "wards_monitored": n,
            "avg_aqi": avg_aqi,
            "avg_confidence": avg_confidence,
            "dominant_source": dominant_source,
            "source_breakdown": source_counts,
            "worst_ward": worst["zone"],
            "worst_ward_aqi": worst["aqi"],
            "is_thin_sample": is_thin_sample,
            "sample_note": sample_note,
        }
