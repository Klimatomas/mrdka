from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from weather_api.config import Settings, get_settings
from weather_api.db import init_db
from weather_api.routers import chat, cities, health, weather
from weather_api.services.assistant import AssistantError, ConversationNotFound
from weather_api.services.weather import CityNotFound, UpstreamError


def _error(status: int, detail: str) -> JSONResponse:
    return JSONResponse({"detail": detail}, status_code=status)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        init_db(settings.db_path)
        yield

    app = FastAPI(title="Weather API", lifespan=lifespan)
    app.dependency_overrides[get_settings] = lambda: settings
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Content-Type", "X-Admin-Token"],
    )

    @app.exception_handler(CityNotFound)
    def _city_not_found(_: Request, __: CityNotFound):
        return _error(404, "City not found")

    @app.exception_handler(UpstreamError)
    def _upstream(_: Request, exc: UpstreamError):
        return _error(502, str(exc))

    @app.exception_handler(ConversationNotFound)
    def _no_conversation(_: Request, __: ConversationNotFound):
        return _error(404, "Conversation not found")

    @app.exception_handler(AssistantError)
    def _assistant(_: Request, exc: AssistantError):
        return _error(502, str(exc))

    app.include_router(health.router)
    for router in (weather.router, cities.router, chat.router):
        app.include_router(router, prefix="/api")
    return app


app = create_app()
