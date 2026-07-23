"""
weather.py
-----------
Implements the Weather tool using the free OpenWeatherMap API.

Get a free API key at: https://openweathermap.org/api
(Sign up -> API keys tab -> copy the default key)
"""

from typing import Dict, Any
import requests

from app.config import settings
from app.logger import get_logger

logger = get_logger(__name__)


class WeatherServiceError(Exception):
    """Raised when the weather API cannot be reached or returns bad data."""
    pass


class WeatherTool:
    """Fetches live weather data for a given city."""

    def __init__(self) -> None:
        self.api_key = settings.WEATHER_API_KEY
        self.base_url = settings.WEATHER_BASE_URL

    def get_weather(self, city: str) -> Dict[str, Any]:
        """
        Fetch current weather for a city.

        Returns a dict with temperature (C), humidity (%), and condition.

        Raises:
            WeatherServiceError: if the API call fails or the city isn't found.
        """
        if not self.api_key:
            logger.error("WEATHER_API_KEY is not set.")
            raise WeatherServiceError("Weather service unavailable.")

        params = {
            "q": city,
            "appid": self.api_key,
            "units": "metric",  # Celsius
        }

        try:
            resp = requests.get(self.base_url, params=params, timeout=10)
        except requests.RequestException as exc:
            logger.error("Weather API request failed: %s", exc)
            raise WeatherServiceError("Weather service unavailable.")

        if resp.status_code == 404:
            logger.warning("City not found: %s", city)
            raise WeatherServiceError(f"Could not find weather data for '{city}'.")

        if resp.status_code != 200:
            logger.error("Weather API returned status %s: %s", resp.status_code, resp.text)
            raise WeatherServiceError("Weather service unavailable.")

        data = resp.json()

        try:
            return {
                "city": data["name"],
                "temperature_c": data["main"]["temp"],
                "humidity_pct": data["main"]["humidity"],
                "condition": data["weather"][0]["description"].title(),
            }
        except (KeyError, IndexError) as exc:
            logger.error("Unexpected weather API response shape: %s", exc)
            raise WeatherServiceError("Weather service unavailable.")
