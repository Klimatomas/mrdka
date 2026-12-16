import logging
import threading
import time
from collections import OrderedDict
from datetime import UTC, datetime, timedelta, timezone
from functools import lru_cache
from typing import Annotated

import requests
from fastapi import Depends

from weather_api.config import Settings, get_settings

log = logging.getLogger(__name__)

OPEN_WEATHER_URL = "https://api.openweathermap.org/data/2.5/weather"


class CityNotFound(Exception):
    pass


class UpstreamError(Exception):
    pass


class TTLCache:
    """Bounded, thread-safe cache with per-entry expiry."""

    def __init__(self, ttl: float = 600, maxsize: int = 512):
        self._ttl, self._maxsize = ttl, maxsize
        self._data: OrderedDict = OrderedDict()
        self._lock = threading.Lock()

    def get(self, key):
        with self._lock:
            item = self._data.get(key)
            if item is None:
                return None
            if item[0] < time.monotonic():
                del self._data[key]
                return None
            return item[1]

    def set(self, key, value) -> None:
        with self._lock:
            self._data[key] = (time.monotonic() + self._ttl, value)
            self._data.move_to_end(key)
            while len(self._data) > self._maxsize:
                self._data.popitem(last=False)


class WeatherService:
    def __init__(self, api_key: str | None, timeout: float = 5):
        self._api_key = api_key
        self._timeout = timeout
        self._cache = TTLCache()

    def get(self, city: str, units: str = "metric") -> dict:
        key = (" ".join(city.lower().split()), units)
        cached = self._cache.get(key)
        if cached is not None:
            return cached
        if not self._api_key:
            raise UpstreamError("OpenWeather API key is not configured")
        try:
            res = requests.get(
                OPEN_WEATHER_URL,
                params={"q": city, "appid": self._api_key, "units": units},
                timeout=self._timeout,
            )
        except requests.RequestException as exc:
            # Exception text can contain the request URL (and so the API key): log the type only.
            log.warning("OpenWeather request failed: %s", type(exc).__name__)
            raise UpstreamError("Weather provider unreachable") from None
        if res.status_code == 404:
            raise CityNotFound(city)
        if res.status_code != 200:
            log.warning("OpenWeather returned HTTP %s", res.status_code)
            raise UpstreamError("Weather provider error")
        try:
            result = self._parse(res.json(), units)
        except (ValueError, KeyError, IndexError, TypeError):
            log.warning("OpenWeather returned an unexpected payload")
            raise UpstreamError("Weather provider returned invalid data") from None
        self._cache.set(key, result)
        return result

    @staticmethod
    def _parse(data: dict, units: str) -> dict:
        tz = timezone(timedelta(seconds=data.get("timezone", 0)))

        def clock(ts: int) -> str:
            return datetime.fromtimestamp(ts, UTC).astimezone(tz).strftime("%H:%M")

        main, wind, sys = data["main"], data.get("wind", {}), data["sys"]
        return {
            "id": data["id"],
            "name": data["name"],
            "country": sys.get("country", ""),
            "description": data["weather"][0]["description"],
            "icon": data["weather"][0]["icon"],
            "temp": main["temp"],
            "feels_like": main["feels_like"],
            "temp_min": main["temp_min"],
            "temp_max": main["temp_max"],
            "pressure": main["pressure"],
            "humidity": main["humidity"],
            "wind_speed": wind.get("speed", 0),
            "wind_deg": wind.get("deg", 0),
            "visibility": data.get("visibility"),
            "sunrise": clock(sys["sunrise"]),
            "sunset": clock(sys["sunset"]),
            "units": units,
        }


@lru_cache
def _service(api_key: str | None) -> WeatherService:
    return WeatherService(api_key)


def get_weather_service(settings: Annotated[Settings, Depends(get_settings)]) -> WeatherService:
    return _service(settings.open_weather_api_key)


WeatherDep = Annotated[WeatherService, Depends(get_weather_service)]
