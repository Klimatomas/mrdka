from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, StringConstraints

Units = Literal["metric", "imperial"]
Tone = Literal["friendly", "flirty"]


class Weather(BaseModel):
    id: int
    name: str
    country: str
    description: str
    icon: str
    temp: float
    feels_like: float
    temp_min: float
    temp_max: float
    pressure: int
    humidity: int
    wind_speed: float
    wind_deg: int
    visibility: int | None
    sunrise: str
    sunset: str
    units: Units


class CityIn(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class CityCreated(BaseModel):
    id: int
    name: str


class CityOut(BaseModel):
    id: int
    name: str
    searches: int
    weather: Weather | None


class ChatIn(BaseModel):
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
    conversation_id: UUID | None = None
    tone: Tone = "friendly"


class ChatOut(BaseModel):
    reply: str
    conversation_id: UUID
