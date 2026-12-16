import json
import logging
import sqlite3
import uuid
from functools import lru_cache
from typing import Annotated

import openai
from fastapi import Depends
from pydantic import BaseModel, ValidationError

from weather_api.config import Settings, get_settings
from weather_api.db import now
from weather_api.prompts import build_system_prompt
from weather_api.schemas import Tone
from weather_api.services import cities as city_service
from weather_api.services.weather import CityNotFound, UpstreamError, WeatherService

log = logging.getLogger(__name__)

HISTORY_LIMIT = 20
MAX_TOOL_ROUNDS = 5


class ConversationNotFound(Exception):
    pass


class AssistantError(Exception):
    pass


class WeatherArgs(BaseModel):
    city: str
    units: str = "metric"


class NoArgs(BaseModel):
    pass


class DeleteArgs(BaseModel):
    id: int


def _tool(name: str, description: str, properties: dict) -> dict:
    return {
        "type": "function",
        "name": name,
        "description": description,
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": properties,
            "required": list(properties),
            "additionalProperties": False,
        },
    }


TOOLS = {
    "get_weather": _tool(
        "get_weather",
        "Get the current weather for a city. Use 'City,CC' with an ISO country code, e.g. 'Prague,CZ'.",
        {
            "city": {"type": "string", "description": "City name, optionally with country code."},
            "units": {
                "type": "string",
                "enum": ["metric", "imperial"],
                "description": "metric = Celsius and m/s, imperial = Fahrenheit and mph.",
            },
        },
    ),
    "list_cities": _tool(
        "list_cities",
        "List the user's saved cities (id and name) with their current weather in metric units.",
        {},
    ),
    "delete_city": _tool(
        "delete_city",
        "Permanently delete a saved city by its numeric id (see list_cities). "
        "Only call this when the user explicitly asks to delete that city.",
        {"id": {"type": "integer", "description": "Id of the saved city."}},
    ),
}
ARG_MODELS = {"get_weather": WeatherArgs, "list_cities": NoArgs, "delete_city": DeleteArgs}


def run_tool(name: str, raw_args: str, conn: sqlite3.Connection, weather: WeatherService, allowed: set[str]) -> str:
    """Execute one tool call. Failures come back as text for the model, never as exceptions."""
    if name not in allowed:
        return f"Error: unknown tool {name!r}."
    try:
        args = ARG_MODELS[name].model_validate_json(raw_args or "{}")
        if name == "get_weather":
            if args.units not in ("metric", "imperial"):
                return "Error: units must be 'metric' or 'imperial'."
            return json.dumps(weather.get(args.city, args.units))
        if name == "list_cities":
            return json.dumps(city_service.list_with_weather(conn, weather))
        deleted = city_service.delete_city(conn, args.id)
        return "Deleted." if deleted else f"Error: no saved city with id {args.id}."
    except ValidationError as exc:
        return f"Error: invalid arguments: {exc.errors(include_url=False, include_context=False)}"
    except CityNotFound:
        return "Error: city not found."
    except UpstreamError as exc:
        return f"Error: weather lookup failed: {exc}"


def _history(conn: sqlite3.Connection, conversation_id: str) -> list[dict]:
    rows = conn.execute(
        "SELECT role, content FROM messages WHERE conversation_id = ? ORDER BY id DESC LIMIT ?",
        (conversation_id, HISTORY_LIMIT),
    ).fetchall()
    return [{"role": r["role"], "content": r["content"]} for r in reversed(rows)]


def reply(
    conn: sqlite3.Connection,
    client: openai.OpenAI,
    weather: WeatherService,
    model: str,
    message: str,
    conversation_id: str | None,
    is_admin: bool,
    tone: Tone = "friendly",
) -> tuple[str, str]:
    if conversation_id is None:
        conversation_id, history = str(uuid.uuid4()), []
    else:
        if not conn.execute("SELECT 1 FROM conversations WHERE id = ?", (conversation_id,)).fetchone():
            raise ConversationNotFound(conversation_id)
        history = _history(conn, conversation_id)

    allowed = {"get_weather", "list_cities"} | ({"delete_city"} if is_admin else set())
    tools = [TOOLS[n] for n in TOOLS if n in allowed]
    saved = [{"id": c["id"], "name": c["name"]} for c in city_service.list_cities(conn)]
    instructions = build_system_prompt(saved, tone)
    items: list = [*history, {"role": "user", "content": message}]

    try:
        for round_no in range(MAX_TOOL_ROUNDS + 1):
            extra = {"tool_choice": "none"} if round_no == MAX_TOOL_ROUNDS else {}
            response = client.responses.create(
                model=model, instructions=instructions, input=items, tools=tools, **extra
            )
            calls = [i for i in response.output if i.type == "function_call"]
            if not calls:
                break
            items.extend(response.output)
            for call in calls:
                output = run_tool(call.name, call.arguments, conn, weather, allowed)
                items.append({"type": "function_call_output", "call_id": call.call_id, "output": output})
    except openai.OpenAIError as exc:
        log.warning("OpenAI request failed: %s", type(exc).__name__)
        raise AssistantError("The assistant is unavailable") from None

    text = response.output_text
    with conn:
        conn.execute("INSERT OR IGNORE INTO conversations (id, created) VALUES (?, ?)", (conversation_id, now()))
        conn.executemany(
            "INSERT INTO messages (conversation_id, role, content, created) VALUES (?, ?, ?, ?)",
            [(conversation_id, "user", message, now()), (conversation_id, "assistant", text, now())],
        )
    return text, conversation_id


@lru_cache
def _client(api_key: str) -> openai.OpenAI:
    return openai.OpenAI(api_key=api_key, timeout=30, max_retries=1)


def get_openai_client(settings: Annotated[Settings, Depends(get_settings)]) -> openai.OpenAI | None:
    return _client(settings.openai_api_key) if settings.openai_api_key else None
