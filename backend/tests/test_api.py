import pytest
from fastapi.testclient import TestClient

from weather_api.config import Settings
from weather_api.main import create_app
from weather_api.services.assistant import get_openai_client

ADMIN = {"X-Admin-Token": "secret"}


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_weather_ok_and_records_search(client):
    r = client.get("/api/weather", params={"city": "Prague,CZ", "units": "imperial"})
    assert r.status_code == 200 and r.json()["units"] == "imperial"
    prague = next(c for c in client.get("/api/cities").json() if c["name"] == "Prague,CZ")
    assert prague["searches"] == 1


@pytest.mark.parametrize(
    ("params", "status"),
    [
        ({"city": "Atlantis"}, 404),
        ({"city": "down"}, 502),
        ({"city": "  "}, 422),
        ({}, 422),
        ({"city": "Prague", "units": "kelvin"}, 422),
    ],
)
def test_weather_errors(client, params, status):
    r = client.get("/api/weather", params=params)
    assert r.status_code == status and "detail" in r.json()


def test_cities_list_seed_and_failed_weather_is_null(client):
    cities = client.get("/api/cities").json()
    assert len(cities) == 4 and cities[0]["weather"]["name"] == "Prague"
    client.post("/api/cities", json={"name": "Atlantis"})
    by_name = {c["name"]: c for c in client.get("/api/cities").json()}
    assert by_name["Atlantis"]["weather"] is None and by_name["Prague,CZ"]["weather"]


def test_add_city(client):
    r = client.post("/api/cities", json={"name": " Brno,CZ "})
    assert r.status_code == 201 and r.json()["name"] == "Brno,CZ"
    assert client.post("/api/cities", json={"name": "brno,cz"}).status_code == 409
    assert client.post("/api/cities", json={"name": "  "}).status_code == 422
    assert client.post("/api/cities", json={"name": "x" * 101}).status_code == 422


def test_sql_injection_inputs_are_data(client):
    evil = "x'); DROP TABLE cities; --"
    assert client.post("/api/cities", json={"name": evil}).status_code == 201
    assert client.get("/api/cities", params={"search": "' OR '1'='1"}).json() == []
    assert client.get("/api/cities", params={"search": "%"}).json() == []
    assert client.get("/api/weather", params={"city": evil}).status_code == 200
    names = [c["name"] for c in client.get("/api/cities").json()]
    assert evil in names and len(names) == 5


def test_delete_requires_admin_token(client):
    assert client.delete("/api/cities/1").status_code == 403
    assert client.delete("/api/cities/1", headers={"X-Admin-Token": "nope"}).status_code == 403
    assert client.delete("/api/cities/1", params={"token": "secret"}).status_code == 403
    assert client.delete("/api/cities/999", headers=ADMIN).status_code == 404
    assert client.delete("/api/cities/1", headers=ADMIN).status_code == 204
    assert len(client.get("/api/cities").json()) == 3


def test_delete_refused_when_no_token_configured(tmp_path):
    app = create_app(Settings(db_path=str(tmp_path / "t.db"), admin_token=None))
    with TestClient(app) as c:
        assert c.delete("/api/cities/1", headers={"X-Admin-Token": ""}).status_code == 403
        assert c.delete("/api/cities/1", headers=ADMIN).status_code == 403


def test_chat_503_without_openai_key(tmp_path):
    app = create_app(Settings(db_path=str(tmp_path / "t.db"), openai_api_key=None))
    app.dependency_overrides[get_openai_client] = lambda: None
    with TestClient(app) as c:
        assert c.post("/api/chat", json={"message": "hi"}).status_code == 503
