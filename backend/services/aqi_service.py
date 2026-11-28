"""
services/aqi_service.py — Live AQI Data Service
=================================================
Fetches real-time air quality data from the WAQI API and
saves it to the database. Never fabricates live values.
"""

from urllib.parse import quote
import requests
from config import WAQI_API_TOKEN, WAQI_BASE_URL, get_aqi_category
from models.aqi_history import save_aqi_reading, get_latest_aqi, get_aqi_history

DEMO_MODE_MSG = "WAQI API token not configured. Configure WAQI_API_TOKEN in .env for live data."


def _extract_pollutant(iaqi: dict, key: str):
    """Safely extracts a pollutant value from WAQI iaqi dict."""
    try:
        return float(iaqi.get(key, {}).get("v", None))
    except (TypeError, ValueError):
        return None


def fetch_aqi_for_city(city: str) -> dict:
    """
    Fetches live AQI data for a city from the WAQI API.

    Args:
        city (str): City name e.g. "Delhi"

    Returns:
        dict with keys: success, live, city, aqi, category, color,
                        pm25, pm10, no2, o3, co, temperature, humidity,
                        description, message (error message if any)
    """
    if not WAQI_API_TOKEN or WAQI_API_TOKEN in ("your_waqi_token_here", "demo"):
        return _demo_response(city)

    safe_city = quote(city.strip(), safe="")
    url = f"{WAQI_BASE_URL}/feed/{safe_city}/"
    try:
        resp = requests.get(url, params={"token": WAQI_API_TOKEN}, timeout=10)
        resp.raise_for_status()
        data = resp.json()
    except requests.exceptions.ConnectionError:
        return {"success": False, "error": "Network error. Check your internet connection."}
    except requests.exceptions.Timeout:
        return {"success": False, "error": "WAQI API timed out. Try again shortly."}
    except Exception:
        return {"success": False, "error": "Unable to fetch live AQI data from WAQI API."}

    if data.get("status") != "ok":
        msg = data.get("data", "City not found or API error.")
        return {"success": False, "error": f"WAQI error: {msg}"}

    station = data["data"]
    aqi_raw = station.get("aqi", 0)

    # Handle "-" or non-integer AQI values from WAQI
    try:
        aqi_value = int(aqi_raw)
    except (TypeError, ValueError):
        return {"success": False, "error": f"Invalid AQI data for city '{city}'."}

    iaqi = station.get("iaqi", {})
    category_info = get_aqi_category(aqi_value)

    pm25 = _extract_pollutant(iaqi, "pm25")
    pm10 = _extract_pollutant(iaqi, "pm10")
    no2  = _extract_pollutant(iaqi, "no2")
    o3   = _extract_pollutant(iaqi, "o3")
    co   = _extract_pollutant(iaqi, "co")
    temperature = _extract_pollutant(iaqi, "t")
    humidity    = _extract_pollutant(iaqi, "h")

    # Persist to database
    try:
        save_aqi_reading(
            city=city, aqi_value=aqi_value,
            category=category_info["label"],
            pm25=pm25, pm10=pm10, no2=no2,
            o3=o3, co=co,
            temperature=temperature, humidity=humidity
        )
    except Exception:
        pass  # Don't fail the response if DB write fails

    # Dominant pollutant
    dominant = station.get("dominentpol", "pm25")

    return {
        "success": True,
        "live": True,
        "city": station.get("city", {}).get("name", city),
        "aqi": aqi_value,
        "category": category_info["label"],
        "category_key": category_info["key"],
        "color": category_info["color"],
        "description": category_info["description"],
        "dominant_pollutant": dominant,
        "pm25": pm25,
        "pm10": pm10,
        "no2": no2,
        "o3": o3,
        "co": co,
        "temperature": temperature,
        "humidity": humidity,
    }


def get_city_history(city: str, limit: int = 10) -> list:
    """Returns historical AQI readings for a city from the database."""
    return get_aqi_history(city, limit=limit)


def _demo_response(city: str) -> dict:
    """
    Returns clearly-labelled demo data when WAQI token is not configured.
    Never presented as live data.
    """
    demo_aqi = 158
    cat = get_aqi_category(demo_aqi)
    return {
        "success": True,
        "live": False,
        "demo": True,
        "demo_notice": "DEMO DATA — Configure WAQI_API_TOKEN in .env for live readings.",
        "city": city,
        "aqi": demo_aqi,
        "category": cat["label"],
        "category_key": cat["key"],
        "color": cat["color"],
        "description": cat["description"],
        "dominant_pollutant": "pm25",
        "pm25": 112.4,
        "pm10": 180.0,
        "no2": 55.2,
        "o3": 42.1,
        "co": 1.2,
        "temperature": 18.0,
        "humidity": 72.0,
    }
