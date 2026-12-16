from typing import Annotated

import openai
from fastapi import APIRouter, Depends, Header, HTTPException

from weather_api.config import Settings, get_settings
from weather_api.db import Db
from weather_api.routers.cities import is_admin
from weather_api.schemas import ChatIn, ChatOut
from weather_api.services import assistant
from weather_api.services.weather import WeatherDep

router = APIRouter()


@router.post("/chat", response_model=ChatOut)
def chat(
    body: ChatIn,
    db: Db,
    weather: WeatherDep,
    settings: Annotated[Settings, Depends(get_settings)],
    client: Annotated[openai.OpenAI | None, Depends(assistant.get_openai_client)],
    x_admin_token: Annotated[str | None, Header()] = None,
):
    if client is None:
        raise HTTPException(503, "The assistant is not configured")
    text, conversation_id = assistant.reply(
        db,
        client,
        weather,
        settings.openai_model,
        body.message,
        str(body.conversation_id) if body.conversation_id else None,
        is_admin(settings, x_admin_token),
        body.tone,
    )
    return {"reply": text, "conversation_id": conversation_id}
