from __future__ import annotations
from dataclasses import dataclass
import re
import requests

@dataclass
class WeatherResult:
    ok: bool
    message: str

WEATHER_BLOCK = "Web search is only enabled for weather."

def is_weather_question(q: str) -> bool:
    ql = q.lower()
    patterns = [
        r"\bweather\b", r"\btemperature\b", r"\brain\b", r"\bsnow\b",
        r"\bforecast\b", r"\bhumidity\b", r"\bwind\b"
    ]
    return any(re.search(p, ql) for p in patterns)

def extract_location(q: str) -> str:
    """
    Tries to extract location from phrases like:
    - weather in Boston
    - forecast at New York
    Returns "" if not found.
    """
    m = re.search(r"\b(in|at|for)\s+([a-zA-Z .,'-]{2,})", q)
    if m:
        return m.group(2).strip()
    return ""

def fetch_weather(location: str) -> WeatherResult:
    """
    Open-Meteo geocoding + current weather (no API key).
    If location is empty, ask user to specify a city.
    """
    if not location:
        return WeatherResult(
            ok=False,
            message="Please specify a city (example: “weather in Boston”)."
        )

    try:
        # 1) Geocode
        geo_url = "https://geocoding-api.open-meteo.com/v1/search"
        geo = requests.get(geo_url, params={"name": location, "count": 1, "language": "en", "format": "json"}, timeout=10)
        if geo.status_code != 200:
            return WeatherResult(ok=False, message=f"Weather lookup failed (geocoding status {geo.status_code}).")

        geo_data = geo.json()
        results = geo_data.get("results") or []
        if not results:
            return WeatherResult(ok=False, message=f"I couldn’t find that location: {location}")

        place = results[0]
        lat = place["latitude"]
        lon = place["longitude"]
        name = place.get("name", location)
        country = place.get("country", "")

        # 2) Current weather
        wx_url = "https://api.open-meteo.com/v1/forecast"
        wx = requests.get(
            wx_url,
            params={
                "latitude": lat,
                "longitude": lon,
                "current": "temperature_2m,relative_humidity_2m,wind_speed_10m",
                "timezone": "auto"
            },
            timeout=10,
        )
        if wx.status_code != 200:
            return WeatherResult(ok=False, message=f"Weather lookup failed (forecast status {wx.status_code}).")

        wx_data = wx.json()
        cur = wx_data.get("current") or {}
        t = cur.get("temperature_2m")
        h = cur.get("relative_humidity_2m")
        w = cur.get("wind_speed_10m")

        msg = f"{name}{', ' + country if country else ''}: {t}°C, humidity {h}%, wind {w} km/h."
        return WeatherResult(ok=True, message=msg)

    except requests.exceptions.Timeout:
        return WeatherResult(ok=False, message="Weather lookup timed out. Try again.")
    except Exception as e:
        return WeatherResult(ok=False, message=f"Weather lookup failed: {e}")