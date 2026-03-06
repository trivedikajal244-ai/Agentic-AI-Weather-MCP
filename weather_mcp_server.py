"""
MCP Weather Tool Server

An MCP-compliant server that exposes a weather tool for retrieving
current weather conditions using the National Weather Service API
(https://api.weather.gov/).
"""

import json
import httpx
from mcp.server.fastmcp import FastMCP

# Initialize MCP server
mcp = FastMCP("WeatherServer")

# US city coordinates for geocoding (common cities)
# The NWS API requires latitude/longitude, so we map city names to coordinates
CITY_COORDINATES: dict[str, tuple[float, float]] = {
    "new york": (40.7128, -74.0060),
    "new york city": (40.7128, -74.0060),
    "nyc": (40.7128, -74.0060),
    "los angeles": (34.0522, -118.2437),
    "la": (34.0522, -118.2437),
    "chicago": (41.8781, -87.6298),
    "houston": (29.7604, -95.3698),
    "phoenix": (33.4484, -112.0740),
    "philadelphia": (39.9526, -75.1652),
    "san antonio": (29.4241, -98.4936),
    "san diego": (32.7157, -117.1611),
    "dallas": (32.7767, -96.7970),
    "san jose": (37.3382, -121.8863),
    "austin": (30.2672, -97.7431),
    "jacksonville": (30.3322, -81.6557),
    "fort worth": (32.7555, -97.3308),
    "columbus": (39.9612, -82.9988),
    "charlotte": (35.2271, -80.8431),
    "indianapolis": (39.7684, -86.1581),
    "san francisco": (37.7749, -122.4194),
    "seattle": (47.6062, -122.3321),
    "denver": (39.7392, -104.9903),
    "washington": (38.9072, -77.0369),
    "washington dc": (38.9072, -77.0369),
    "dc": (38.9072, -77.0369),
    "nashville": (36.1627, -86.7816),
    "oklahoma city": (35.4676, -97.5164),
    "el paso": (31.7619, -106.4850),
    "boston": (42.3601, -71.0589),
    "portland": (45.5152, -122.6784),
    "las vegas": (36.1699, -115.1398),
    "memphis": (35.1495, -90.0490),
    "louisville": (38.2527, -85.7585),
    "baltimore": (39.2904, -76.6122),
    "milwaukee": (43.0389, -87.9065),
    "albuquerque": (35.0844, -106.6504),
    "tucson": (32.2226, -110.9747),
    "fresno": (36.7378, -119.7871),
    "sacramento": (38.5816, -121.4944),
    "mesa": (33.4152, -111.8315),
    "kansas city": (39.0997, -94.5786),
    "atlanta": (33.7490, -84.3880),
    "omaha": (41.2565, -95.9345),
    "colorado springs": (38.8339, -104.8214),
    "raleigh": (35.7796, -78.6382),
    "long beach": (33.7701, -118.1937),
    "virginia beach": (36.8529, -75.9780),
    "miami": (25.7617, -80.1918),
    "oakland": (37.8044, -122.2712),
    "minneapolis": (44.9778, -93.2650),
    "tulsa": (36.1540, -95.9928),
    "tampa": (27.9506, -82.4572),
    "arlington": (32.7357, -97.1081),
    "new orleans": (29.9511, -90.0715),
    "cleveland": (41.4993, -81.6944),
    "honolulu": (21.3069, -157.8583),
    "anaheim": (33.8366, -117.9143),
    "pittsburgh": (40.4406, -79.9959),
    "detroit": (42.3314, -83.0458),
    "st louis": (38.6270, -90.1994),
    "saint louis": (38.6270, -90.1994),
    "anchorage": (61.2181, -149.9003),
    "orlando": (28.5383, -81.3792),
    "salt lake city": (40.7608, -111.8910),
    "buffalo": (42.8864, -78.8784),
    "cincinnati": (39.1031, -84.5120),
    "boise": (43.6150, -116.2023),
    "charleston": (32.7765, -79.9311),
    "savannah": (32.0809, -81.0912),
    "richmond": (37.5407, -77.4360),
    "birmingham": (33.5186, -86.8104),
    "des moines": (41.5868, -93.6250),
    "madison": (43.0731, -89.4012),
    "little rock": (34.7465, -92.2896),
    "jackson": (32.2988, -90.1848),
    "hartford": (41.7658, -72.6734),
    "providence": (41.8240, -71.4128),
    "knoxville": (35.9606, -83.9207),
    "chattanooga": (35.0456, -85.3097),
    "lexington": (38.0406, -84.5037),
    "fargo": (46.8772, -96.7898),
    "sioux falls": (43.5446, -96.7311),
    "billings": (45.7833, -108.5007),
    "cheyenne": (41.1400, -104.8202),
    "burlington": (44.4759, -73.2121),
    "portland maine": (43.6591, -70.2568),
    "juneau": (58.3005, -134.4197),
    "fairbanks": (64.8378, -147.7164),
}


async def get_coordinates(city_name: str) -> tuple[float, float] | None:
    """
    Get latitude and longitude for a city name.
    First checks the local lookup table, then falls back to a geocoding approach.
    """
    normalized = city_name.strip().lower()

    # Check local lookup table
    if normalized in CITY_COORDINATES:
        return CITY_COORDINATES[normalized]

    # Fallback: try to use the NWS API search or return None
    # NWS doesn't have a geocoding endpoint, so we rely on our lookup table
    return None


async def fetch_weather_data(lat: float, lon: float) -> dict:
    """
    Fetch weather data from the National Weather Service API.

    Steps:
    1. Get the grid point info for the given coordinates
    2. Use the grid point to fetch the current forecast
    """
    headers = {
        "User-Agent": "WeatherAgentMCP/1.0 (weather-agent-mcp@example.com)",
        "Accept": "application/geo+json",
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        # Step 1: Get grid point information
        points_url = f"https://api.weather.gov/points/{lat},{lon}"
        points_response = await client.get(points_url, headers=headers)
        points_response.raise_for_status()
        points_data = points_response.json()

        properties = points_data.get("properties", {})
        forecast_url = properties.get("forecast")
        city = properties.get("relativeLocation", {}).get("properties", {}).get("city", "Unknown")
        state = properties.get("relativeLocation", {}).get("properties", {}).get("state", "Unknown")

        if not forecast_url:
            raise ValueError("Could not determine forecast URL from NWS API response.")

        # Step 2: Get the forecast
        forecast_response = await client.get(forecast_url, headers=headers)
        forecast_response.raise_for_status()
        forecast_data = forecast_response.json()

        periods = forecast_data.get("properties", {}).get("periods", [])

        if not periods:
            raise ValueError("No forecast periods found in NWS API response.")

        # Get current period (first period is the current/upcoming forecast)
        current = periods[0]

        # Also get the observation stations for current conditions
        observation_url = properties.get("observationStations")
        current_temp = None
        current_conditions = None

        if observation_url:
            try:
                stations_response = await client.get(observation_url, headers=headers)
                stations_response.raise_for_status()
                stations_data = stations_response.json()
                station_features = stations_data.get("features", [])

                if station_features:
                    station_id = station_features[0].get("properties", {}).get("stationIdentifier")
                    if station_id:
                        obs_url = f"https://api.weather.gov/stations/{station_id}/observations/latest"
                        obs_response = await client.get(obs_url, headers=headers)
                        obs_response.raise_for_status()
                        obs_data = obs_response.json()
                        obs_props = obs_data.get("properties", {})

                        temp_c = obs_props.get("temperature", {}).get("value")
                        if temp_c is not None:
                            current_temp = round(temp_c * 9 / 5 + 32, 1)

                        current_conditions = obs_props.get("textDescription")
            except (httpx.HTTPError, KeyError, ValueError):
                # If observation data is unavailable, fall back to forecast data
                pass

        return {
            "location": f"{city}, {state}",
            "current_period": current.get("name", "Now"),
            "temperature": current_temp if current_temp is not None else current.get("temperature"),
            "temperature_unit": "F",
            "conditions": current_conditions or current.get("shortForecast", "Unknown"),
            "detailed_forecast": current.get("detailedForecast", ""),
            "wind_speed": current.get("windSpeed", "Unknown"),
            "wind_direction": current.get("windDirection", "Unknown"),
            "is_daytime": current.get("isDaytime", True),
            "forecast_periods": [
                {
                    "name": p.get("name", ""),
                    "temperature": p.get("temperature"),
                    "temperature_unit": "F",
                    "conditions": p.get("shortForecast", ""),
                    "wind_speed": p.get("windSpeed", ""),
                    "wind_direction": p.get("windDirection", ""),
                }
                for p in periods[:6]  # Next 6 periods (roughly 3 days)
            ],
        }


@mcp.tool()
async def get_weather(city: str) -> str:
    """
    Get current weather conditions for a US city.

    Retrieves real-time weather data from the National Weather Service API
    (api.weather.gov) including temperature, conditions, wind, and forecast.

    Args:
        city: Name of the US city (e.g., "Seattle", "New York", "Chicago")

    Returns:
        JSON string containing current weather data and forecast
    """
    coordinates = await get_coordinates(city)

    if coordinates is None:
        return json.dumps({
            "error": True,
            "message": (
                f"City '{city}' not found in our database. "
                "Please try a major US city name (e.g., Seattle, New York, Chicago). "
                "Note: The National Weather Service API only covers US locations."
            ),
        })

    lat, lon = coordinates

    try:
        weather_data = await fetch_weather_data(lat, lon)
        return json.dumps({
            "error": False,
            "data": weather_data,
        })
    except httpx.HTTPStatusError as e:
        return json.dumps({
            "error": True,
            "message": f"NWS API returned status {e.response.status_code}: {e.response.text[:200]}",
        })
    except httpx.HTTPError as e:
        return json.dumps({
            "error": True,
            "message": f"Failed to connect to NWS API: {str(e)}",
        })
    except ValueError as e:
        return json.dumps({
            "error": True,
            "message": str(e),
        })


if __name__ == "__main__":
    mcp.run(transport="stdio")
