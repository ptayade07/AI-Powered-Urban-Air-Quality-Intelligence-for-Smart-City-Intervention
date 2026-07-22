# Synthetic ward-level data for demo purposes, across 3 cities.
# In production this would be pulled from CAAQMS stations, traffic APIs,
# municipal construction-permit registries, and industrial stack registries.
# AQI levels and ward character are set to roughly track the real 2024-25
# pattern described in the problem statement: Delhi worst, Bengaluru/Chennai
# moderate with visible deterioration.

CITIES = {
    "Bengaluru": [
        {
            "zone": "Whitefield", "city": "Bengaluru", "aqi": 187, "pm25": 112,
            "traffic_density": "high", "construction_permits_active": 6,
            "industrial_proximity_km": 3.2, "wind_dir": "NE", "wind_speed_kmph": 8,
            "sensitive_sites": {"schools": 4, "hospitals": 1, "elderly_homes": 0},
            "language": "Kannada", "lat": 12.9698, "lon": 77.7500,
        },
        {
            "zone": "Peenya Industrial Area", "city": "Bengaluru", "aqi": 241, "pm25": 168,
            "traffic_density": "medium", "construction_permits_active": 1,
            "industrial_proximity_km": 0.4, "wind_dir": "NE", "wind_speed_kmph": 8,
            "sensitive_sites": {"schools": 2, "hospitals": 0, "elderly_homes": 1},
            "language": "Kannada", "lat": 13.0280, "lon": 77.5200,
        },
        {
            "zone": "Koramangala", "city": "Bengaluru", "aqi": 142, "pm25": 78,
            "traffic_density": "high", "construction_permits_active": 3,
            "industrial_proximity_km": 12.0, "wind_dir": "NE", "wind_speed_kmph": 6,
            "sensitive_sites": {"schools": 5, "hospitals": 2, "elderly_homes": 1},
            "language": "Kannada", "lat": 12.9352, "lon": 77.6245,
        },
        {
            "zone": "Electronic City", "city": "Bengaluru", "aqi": 96, "pm25": 48,
            "traffic_density": "medium", "construction_permits_active": 9,
            "industrial_proximity_km": 2.1, "wind_dir": "SW", "wind_speed_kmph": 11,
            "sensitive_sites": {"schools": 3, "hospitals": 1, "elderly_homes": 0},
            "language": "Kannada", "lat": 12.8452, "lon": 77.6602,
        },
        {
            "zone": "Jayanagar", "city": "Bengaluru", "aqi": 78, "pm25": 34,
            "traffic_density": "medium", "construction_permits_active": 2,
            "industrial_proximity_km": 15.0, "wind_dir": "SW", "wind_speed_kmph": 11,
            "sensitive_sites": {"schools": 6, "hospitals": 3, "elderly_homes": 2},
            "language": "Kannada", "lat": 12.9250, "lon": 77.5938,
        },
        {
            "zone": "Yeshwanthpur Rail Yard", "city": "Bengaluru", "aqi": 205, "pm25": 141,
            "traffic_density": "high", "construction_permits_active": 0,
            "industrial_proximity_km": 1.1, "wind_dir": "NE", "wind_speed_kmph": 8,
            "sensitive_sites": {"schools": 1, "hospitals": 0, "elderly_homes": 0},
            "language": "Kannada", "lat": 13.0284, "lon": 77.5540,
        },
    ],
    "Chennai": [
        {
            "zone": "Adyar", "city": "Chennai", "aqi": 74, "pm25": 33,
            "traffic_density": "medium", "construction_permits_active": 2,
            "industrial_proximity_km": 18.0, "wind_dir": "SE", "wind_speed_kmph": 14,
            "sensitive_sites": {"schools": 5, "hospitals": 2, "elderly_homes": 1},
            "language": "Tamil", "lat": 13.0012, "lon": 80.2565,
        },
        {
            "zone": "T Nagar", "city": "Chennai", "aqi": 132, "pm25": 71,
            "traffic_density": "high", "construction_permits_active": 4,
            "industrial_proximity_km": 10.0, "wind_dir": "SE", "wind_speed_kmph": 12,
            "sensitive_sites": {"schools": 6, "hospitals": 2, "elderly_homes": 1},
            "language": "Tamil", "lat": 13.0418, "lon": 80.2341,
        },
        {
            "zone": "Guindy", "city": "Chennai", "aqi": 110, "pm25": 58,
            "traffic_density": "high", "construction_permits_active": 3,
            "industrial_proximity_km": 3.5, "wind_dir": "SE", "wind_speed_kmph": 13,
            "sensitive_sites": {"schools": 2, "hospitals": 1, "elderly_homes": 0},
            "language": "Tamil", "lat": 13.0067, "lon": 80.2206,
        },
        {
            "zone": "Manali Industrial Belt", "city": "Chennai", "aqi": 198, "pm25": 134,
            "traffic_density": "low", "construction_permits_active": 0,
            "industrial_proximity_km": 0.6, "wind_dir": "SE", "wind_speed_kmph": 15,
            "sensitive_sites": {"schools": 1, "hospitals": 0, "elderly_homes": 0},
            "language": "Tamil", "lat": 13.1667, "lon": 80.2667,
        },
    ],
    "Delhi": [
        {
            "zone": "Anand Vihar", "city": "Delhi", "aqi": 312, "pm25": 228,
            "traffic_density": "high", "construction_permits_active": 5,
            "industrial_proximity_km": 1.8, "wind_dir": "NW", "wind_speed_kmph": 4,
            "sensitive_sites": {"schools": 3, "hospitals": 1, "elderly_homes": 1},
            "language": "Hindi", "lat": 28.6469, "lon": 77.3151,
        },
        {
            "zone": "Okhla Industrial Area", "city": "Delhi", "aqi": 276, "pm25": 196,
            "traffic_density": "medium", "construction_permits_active": 2,
            "industrial_proximity_km": 0.5, "wind_dir": "NW", "wind_speed_kmph": 5,
            "sensitive_sites": {"schools": 2, "hospitals": 0, "elderly_homes": 0},
            "language": "Hindi", "lat": 28.5355, "lon": 77.2751,
        },
        {
            "zone": "Connaught Place", "city": "Delhi", "aqi": 198, "pm25": 132,
            "traffic_density": "high", "construction_permits_active": 1,
            "industrial_proximity_km": 9.0, "wind_dir": "NW", "wind_speed_kmph": 6,
            "sensitive_sites": {"schools": 1, "hospitals": 1, "elderly_homes": 0},
            "language": "Hindi", "lat": 28.6315, "lon": 77.2167,
        },
        {
            "zone": "Dwarka", "city": "Delhi", "aqi": 168, "pm25": 104,
            "traffic_density": "medium", "construction_permits_active": 11,
            "industrial_proximity_km": 7.0, "wind_dir": "NW", "wind_speed_kmph": 7,
            "sensitive_sites": {"schools": 7, "hospitals": 2, "elderly_homes": 2},
            "language": "Hindi", "lat": 28.5921, "lon": 77.0460,
        },
    ],
}

# Flat list of every ward across every city, for the analysis pipeline.
ZONES = [zone for zones in CITIES.values() for zone in zones]
