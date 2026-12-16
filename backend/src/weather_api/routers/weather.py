from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from weather_api.db import Db
from weather_api.schemas import Units, Weather
from weather_api.services import cities as city_service
from weather_api.services.weather import WeatherDep

router = APIRouter()


@router.get("/weather", response_model=Weather)
def get_weather(db: Db, weather: WeatherDep, city: Annotated[str, Query(max_length=100)], units: Units = "metric"):
    city = city.strip()
    if not city:
        raise HTTPException(422, "city must not be blank")
    result = weather.get(city, units)
    city_service.record_search(db, city)
    return result
