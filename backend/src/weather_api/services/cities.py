import logging
import sqlite3
from concurrent.futures import ThreadPoolExecutor

from weather_api.db import now
from weather_api.services.weather import CityNotFound, UpstreamError, WeatherService

log = logging.getLogger(__name__)


class DuplicateCity(Exception):
    pass


def _like(term: str) -> str:
    escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def list_cities(conn: sqlite3.Connection, search: str = "") -> list[dict]:
    rows = conn.execute(
        """
        SELECT c.id, c.name,
               (SELECT COUNT(*) FROM searches s WHERE lower(s.city) = lower(c.name)) AS searches
        FROM cities c WHERE c.name LIKE ? ESCAPE '\\' ORDER BY c.id
        """,
        (_like(search),),
    ).fetchall()
    return [dict(r) for r in rows]


def list_with_weather(conn: sqlite3.Connection, weather: WeatherService, search: str = "") -> list[dict]:
    cities = list_cities(conn, search)

    def lookup(name: str) -> dict | None:
        try:
            return weather.get(name)
        except (CityNotFound, UpstreamError):
            return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lookup, [c["name"] for c in cities]))
    return [{**c, "weather": w} for c, w in zip(cities, results, strict=True)]


def add_city(conn: sqlite3.Connection, name: str) -> dict:
    with conn:
        if conn.execute("SELECT 1 FROM cities WHERE lower(name) = lower(?)", (name,)).fetchone():
            raise DuplicateCity(name)
        cur = conn.execute("INSERT INTO cities (name, created) VALUES (?, ?)", (name, now()))
    return {"id": cur.lastrowid, "name": name}


def delete_city(conn: sqlite3.Connection, city_id: int) -> bool:
    with conn:
        return conn.execute("DELETE FROM cities WHERE id = ?", (city_id,)).rowcount > 0


def record_search(conn: sqlite3.Connection, city: str) -> None:
    with conn:
        conn.execute("INSERT INTO searches (city, searched_at) VALUES (?, ?)", (city, now()))
