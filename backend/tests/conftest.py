from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from weather_api.config import Settings

Settings.model_config["env_file"] = None  # never read the real .env in tests

from weather_api.main import create_app  # noqa: E402
from weather_api.services.assistant import get_openai_client  # noqa: E402
from weather_api.services.weather import CityNotFound, UpstreamError, get_weather_service  # noqa: E402


class FakeWeather:
    def __init__(self):
        self.calls = []

    def get(self, city, units="metric"):
        self.calls.append((city, units))
        if city.lower().startswith("atlantis"):
            raise CityNotFound(city)
        if city.lower().startswith("down"):
            raise UpstreamError("Weather provider error")
        return {
            "id": 1, "name": city.split(",")[0], "country": "CZ", "description": "clear sky",
            "icon": "01d", "temp": 20.5, "feels_like": 19.0, "temp_min": 18.0, "temp_max": 22.0,
            "pressure": 1013, "humidity": 50, "wind_speed": 3.2, "wind_deg": 90, "visibility": None,
            "sunrise": "05:00", "sunset": "20:00", "units": units,
        }  # fmt: skip


class FakeOpenAI:
    """Scripted Responses API: each create() pops the next list of output items."""

    def __init__(self, *scripts):
        self.scripts = list(scripts)
        self.calls = []
        self.responses = SimpleNamespace(create=self._create)

    def _create(self, **kwargs):
        self.calls.append({**kwargs, "input": list(kwargs["input"])})
        text, calls = self.scripts.pop(0) if self.scripts else ("done", [])
        output = [
            SimpleNamespace(type="function_call", call_id=f"c{i}", name=n, arguments=a)
            for i, (n, a) in enumerate(calls)
        ]
        return SimpleNamespace(output=output, output_text=text)


def tool_names(call):
    return {t["name"] for t in call["tools"]}


@pytest.fixture
def weather():
    return FakeWeather()


@pytest.fixture
def openai_fake():
    return FakeOpenAI()


@pytest.fixture
def client(tmp_path, weather, openai_fake):
    settings = Settings(db_path=str(tmp_path / "t.db"), admin_token="secret", openai_api_key="x")
    app = create_app(settings)
    app.dependency_overrides[get_weather_service] = lambda: weather
    app.dependency_overrides[get_openai_client] = lambda: openai_fake
    with TestClient(app) as c:
        yield c
