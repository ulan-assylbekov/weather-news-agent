"""Open-Meteo weather tools exposed over the MCP stdio transport."""

from __future__ import annotations

import json
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from mcp.server.fastmcp import FastMCP


mcp = FastMCP("open-meteo-weather")
WMO_DESCRIPTIONS = {
    0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Rime fog", 51: "Light drizzle", 53: "Moderate drizzle",
    55: "Dense drizzle", 56: "Light freezing drizzle", 57: "Dense freezing drizzle",
    61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain", 66: "Light freezing rain",
    67: "Heavy freezing rain", 71: "Slight snow", 73: "Moderate snow", 75: "Heavy snow",
    77: "Snow grains", 80: "Slight rain showers", 81: "Moderate rain showers",
    82: "Violent rain showers", 85: "Slight snow showers", 86: "Heavy snow showers",
    95: "Thunderstorm", 96: "Thunderstorm with slight hail", 99: "Thunderstorm with heavy hail",
}


def _get_json(url: str) -> dict:
    request = Request(url, headers={"User-Agent": "EPAM-Weather-News-Agent/1.0"})
    try:
        with urlopen(request, timeout=12) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        raise RuntimeError(f"Open-Meteo request failed: {exc}") from exc


def _geocode(location: str) -> dict:
    query = urlencode({"name": location, "count": 5, "language": "en", "format": "json"})
    results = _get_json(f"https://geocoding-api.open-meteo.com/v1/search?{query}").get("results", [])
    if not results:
        raise ValueError(f"I couldn't find a location named '{location}'. Try adding a region or country.")
    # Open-Meteo ranks the most likely match first.
    return results[0]


def _place_name(place: dict) -> str:
    parts = [place.get("name"), place.get("admin1"), place.get("country")]
    return ", ".join(dict.fromkeys(part for part in parts if part))


@mcp.tool()
async def get_current_weather(location: str) -> str:
    """Get current temperature, humidity, wind, and conditions for a city or place."""
    place = _geocode(location)
    params = urlencode({
        "latitude": place["latitude"],
        "longitude": place["longitude"],
        "current": "temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,wind_speed_10m",
        "timezone": "auto",
    })
    payload = _get_json(f"https://api.open-meteo.com/v1/forecast?{params}")
    current = payload.get("current", {})
    code = current.get("weather_code")
    return json.dumps({
        "kind": "current",
        "location": _place_name(place),
        "temperature_c": current.get("temperature_2m"),
        "apparent_temperature_c": current.get("apparent_temperature"),
        "relative_humidity_percent": current.get("relative_humidity_2m"),
        "wind_speed_kmh": current.get("wind_speed_10m"),
        "precipitation_mm": current.get("precipitation"),
        "description": WMO_DESCRIPTIONS.get(code, "Conditions unavailable"),
        "observed_at": current.get("time"),
        "timezone": payload.get("timezone"),
    })


@mcp.tool()
async def get_weather_forecast(location: str, target_date: str = "tomorrow") -> str:
    """Get a daily forecast, including rain chance and high/low temperature.

    target_date can be 'today', 'tomorrow', or an ISO date (YYYY-MM-DD).
    """
    place = _geocode(location)
    params = urlencode({
        "latitude": place["latitude"],
        "longitude": place["longitude"],
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,precipitation_sum",
        "forecast_days": 7,
        "timezone": "auto",
    })
    payload = _get_json(f"https://api.open-meteo.com/v1/forecast?{params}")
    daily = payload.get("daily", {})
    dates = daily.get("time", [])
    if target_date.casefold() == "tomorrow":
        wanted = dates[1] if len(dates) > 1 else ""
    elif target_date.casefold() == "today":
        wanted = dates[0] if dates else ""
    else:
        wanted = target_date
    try:
        index = dates.index(wanted)
    except ValueError as exc:
        raise ValueError(f"No forecast is available for {wanted} at {_place_name(place)}.") from exc
    code = daily.get("weather_code", [None])[index]
    return json.dumps({
        "kind": "forecast",
        "location": _place_name(place),
        "date": wanted,
        "description": WMO_DESCRIPTIONS.get(code, "Conditions unavailable"),
        "temperature_min_c": daily.get("temperature_2m_min", [None])[index],
        "temperature_max_c": daily.get("temperature_2m_max", [None])[index],
        "precipitation_probability_max": daily.get("precipitation_probability_max", [None])[index],
        "precipitation_sum_mm": daily.get("precipitation_sum", [None])[index],
        "timezone": payload.get("timezone"),
    })


if __name__ == "__main__":
    mcp.run(transport="stdio")
