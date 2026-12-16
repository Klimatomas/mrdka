import secrets
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response

from weather_api.config import Settings, get_settings
from weather_api.db import Db
from weather_api.schemas import CityCreated, CityIn, CityOut
from weather_api.services import cities as city_service
from weather_api.services.weather import WeatherDep

router = APIRouter(prefix="/cities")


def is_admin(settings: Settings, token: str | None) -> bool:
    if not settings.admin_token or not token:
        return False
    return secrets.compare_digest(token.encode(), settings.admin_token.encode())


@router.get("", response_model=list[CityOut])
def list_cities(db: Db, weather: WeatherDep, search: Annotated[str, Query(max_length=100)] = ""):
    return city_service.list_with_weather(db, weather, search)


@router.post("", status_code=201, response_model=CityCreated)
def add_city(body: CityIn, db: Db):
    try:
        return city_service.add_city(db, body.name)
    except city_service.DuplicateCity:
        raise HTTPException(409, "City already saved") from None


@router.delete("/{city_id}", status_code=204)
def delete_city(
    city_id: int,
    db: Db,
    settings: Annotated[Settings, Depends(get_settings)],
    x_admin_token: Annotated[str | None, Header()] = None,
):
    if not is_admin(settings, x_admin_token):
        raise HTTPException(403, "Admin token required")
    if not city_service.delete_city(db, city_id):
        raise HTTPException(404, "City not found")
    return Response(status_code=204)
