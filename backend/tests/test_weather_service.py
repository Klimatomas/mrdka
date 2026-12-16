import requests

from weather_api.services import weather as mod
from weather_api.services.weather import CityNotFound, UpstreamError, WeatherService

PAYLOAD = {
    "id": 3067696, "name": "Prague", "timezone": 3600, "visibility": 10000,
    "sys": {"country": "CZ", "sunrise": 1700000000, "sunset": 1700030000},
    "main": {"temp": 5.0, "feels_like": 3.0, "temp_min": 4.0, "temp_max": 6.0, "pressure": 1000, "humidity": 80},
    "weather": [{"description": "mist", "icon": "50d"}],
    "wind": {"speed": 2.0, "deg": 10},
}  # fmt: skip


class Resp:
    def __init__(self, status=200, body=PAYLOAD):
        self.status_code, self._body = status, body

    def json(self):
        return self._body


def patch_get(monkeypatch, *responses):
    calls = []

    def fake_get(url, params, timeout):
        calls.append((url, params, timeout))
        r = responses[min(len(calls), len(responses)) - 1]
        if isinstance(r, Exception):
            raise r
        return r

    monkeypatch.setattr(mod.requests, "get", fake_get)
    return calls


def test_units_passed_upstream_https_and_cache_keyed_by_units(monkeypatch):
    calls = patch_get(monkeypatch, Resp())
    svc = WeatherService("k")
    svc.get("Prague,CZ", "metric")
    svc.get(" prague,cz ", "metric")
    assert len(calls) == 1
    svc.get("Prague,CZ", "imperial")
    assert len(calls) == 2
    assert calls[0][0].startswith("https://") and calls[1][1]["units"] == "imperial" and calls[0][2]


def test_sunrise_in_city_timezone(monkeypatch):
    patch_get(monkeypatch, Resp())
    w = WeatherService("k").get("Prague")
    assert (w["sunrise"], w["sunset"]) == ("23:13", "07:33")  # 22:13 UTC + 1h; 06:33 UTC + 1h


def test_errors_mapped_and_not_cached(monkeypatch, caplog):
    secret_exc = requests.ConnectionError("https://x/?appid=SECRETKEY")
    calls = patch_get(monkeypatch, secret_exc, Resp(404), Resp(500), Resp())
    svc = WeatherService("SECRETKEY")
    for exc in (UpstreamError, CityNotFound, UpstreamError):
        try:
            svc.get("Prague")
        except exc:
            pass
        else:
            raise AssertionError(exc)
    assert svc.get("Prague")["name"] == "Prague" and len(calls) == 4
    assert "SECRETKEY" not in caplog.text


def test_cache_expires_and_is_bounded():
    cache = mod.TTLCache(ttl=-1)
    cache.set("a", 1)
    assert cache.get("a") is None
    small = mod.TTLCache(maxsize=2)
    for k in "abc":
        small.set(k, k)
    assert small.get("a") is None and small.get("c") == "c"
