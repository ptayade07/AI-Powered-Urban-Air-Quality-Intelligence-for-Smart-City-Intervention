"""Hyperlocal Predictive AQI Forecasting Agent.

Owns exactly one job: given a ward's raw wind/proximity data, produce a
24-hour AQI forecast curve. This is a heuristic diurnal-loading model — a
deliberate prototype stand-in for real meteorological-forecast-driven
atmospheric dispersion modelling, which needs live weather-forecast APIs and
a physics engine well beyond hackathon scope. It captures the shape real
dispersion produces (morning + evening rush peaks, boundary-layer collapse
overnight, wind-driven flattening, industrial inversion bump) without
claiming physical accuracy.
"""

DIURNAL_MULTIPLIER = [
    1.15, 1.10, 1.05, 1.00, 0.95, 0.90,   # 00:00-05:00 settling from previous evening
    0.95, 1.20, 1.45, 1.35, 1.15, 1.00,   # 06:00-11:00 morning rush peak ~08:00
    0.90, 0.85, 0.90, 1.00, 1.15, 1.35,   # 12:00-17:00 midday dip, evening rush building
    1.50, 1.40, 1.25, 1.15, 1.10, 1.15,   # 18:00-23:00 evening rush peak ~18:00, slow decay
]


class ForecastAgent:
    """Input: raw ward dict from data.py. Output: forecast fields."""

    def forecast_curve(self, zone: dict, hours: int = 24) -> list[float]:
        dispersion = max(0.55, 1.0 - zone["wind_speed_kmph"] * 0.03)
        inversion_bump = max(0.0, 0.35 - zone["industrial_proximity_km"] * 0.06)
        curve = []
        for h in range(hours):
            mult = DIURNAL_MULTIPLIER[h % 24]
            night = h % 24 in (0, 1, 2, 3, 22, 23)
            night_add = inversion_bump if night else 0.0
            adjusted = 1.0 + (mult - 1.0) * dispersion + night_add
            curve.append(round(zone["aqi"] * adjusted))
        return curve

    def run(self, zone: dict) -> dict:
        curve = self.forecast_curve(zone)
        peak = max(curve)
        return {
            "forecast_24h": curve,
            "forecast_peak": peak,
            "forecast_peak_hour": curve.index(peak),
        }
