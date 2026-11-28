
"""Fetch current weather for a city using Open-Meteo."""

import requests

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"


def fetch_weather_for_city(city: str) -> dict:
    """Return live temperature and humidity for a city."""

    try:
        geo_response = requests.get(
            GEOCODING_URL,
            params={
                "name": city,
                "count": 1,
                "language": "en",
                "format": "json"
            },
            timeout=10
        )
        geo_response.raise_for_status()
        locations = geo_response.json().get("results", [])

        if not locations:
            return {
                "weather_live": False,
                "temperature": None,
                "humidity": None,
                "weather_error": "City not found by weather service."
            }

        location = locations[0]

        weather_response = requests.get(
            WEATHER_URL,
            params={
                "latitude": location["latitude"],
                "longitude": location["longitude"],
                "current": (
                    "temperature_2m,"
                    "relative_humidity_2m,"
                    "apparent_temperature,"
                    "wind_speed_10m"
                ),
                "timezone": "auto"
            },
            timeout=10
        )
        weather_response.raise_for_status()

        current = weather_response.json().get("current", {})
        temperature = current.get("temperature_2m")
        humidity = current.get("relative_humidity_2m")

        if temperature is None or humidity is None:
            raise ValueError("Weather readings are unavailable.")

        return {
            "weather_live": True,
            "temperature": temperature,
            "humidity": humidity,
            "feels_like": current.get("apparent_temperature"),
            "wind_speed": current.get("wind_speed_10m"),
            "weather_source": "Open-Meteo"
        }

    except (requests.RequestException, ValueError, KeyError):
        return {
            "weather_live": False,
            "temperature": None,
            "humidity": None,
            "weather_error": "Live weather is temporarily unavailable."
        }
