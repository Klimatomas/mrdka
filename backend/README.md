# Backend

The weather API and the weather assistant, built with FastAPI, SQLite and the OpenAI API.

## Running it

Copy the example file and fill it in (see Configuration):

```bash
cp .env.example .env
```

With [uv](https://docs.astral.sh/uv/), which installs Python 3.12 for you:

```bash
uv sync
uv run uvicorn weather_api.main:app --reload
uv run pytest
uv run ruff check . && uv run ruff format --check .
```

Or with Docker (reads `.env` from the mounted directory):

```bash
docker compose up --build
docker compose run --rm api pytest
```

The API runs on http://localhost:8000 and its interactive docs on http://localhost:8000/docs.

## Configuration

Environment variables or `.env`:

| Variable               | Default                   | Purpose                                                       |
| ---------------------- | ------------------------- | ------------------------------------------------------------- |
| `OPENAI_API_KEY`       | unset                     | Assistant; `/api/chat` answers 503 without it                 |
| `OPEN_WEATHER_API_KEY` | unset                     | Weather lookups                                               |
| `ADMIN_TOKEN`          | unset                     | Required for deletes; unset means deletes are refused         |
| `OPENAI_MODEL`         | `gpt-6-luna`              | Model used by the assistant                                   |
| `DB_PATH`              | `weather.db`              | SQLite file                                                   |
| `CORS_ORIGINS`         | `["http://localhost:5173"]` | JSON list of allowed origins (no credentials)               |

## Endpoints

Errors use FastAPI's `{"detail": ...}` shape with a real status code.

| Endpoint                                       | What it does                                                       |
| ---------------------------------------------- | ------------------------------------------------------------------ |
| `GET /api/weather?city=Prague,CZ&units=metric` | Current weather (`metric` or `imperial`); cached for 10 minutes    |
| `GET /api/cities?search=`                      | Saved cities with search counts and weather (`null` if it failed)  |
| `POST /api/cities`                             | Save a city, body `{"name": "Brno,CZ"}` (201, 409 on duplicate)    |
| `DELETE /api/cities/{id}`                      | Remove a city; needs the `X-Admin-Token` header (204)              |
| `POST /api/chat`                               | `{"message", "conversation_id"?, "tone"?}`; the reply carries the id to reuse, `tone` is `friendly` (default) or `flirty` |
| `GET /health`                                  | Liveness only                                                      |

Chat conversations are stored in SQLite and the last 20 messages are sent to the model. The assistant can delete
a saved city only when the chat request carries a valid `X-Admin-Token`; otherwise the tool is not offered.

## Layout

`src/weather_api`: `main.py` (app factory), `config.py`, `db.py`, `schemas.py`, `prompts.py`, `routers/`, `services/`.
