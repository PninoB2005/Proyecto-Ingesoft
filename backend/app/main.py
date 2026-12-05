"""Composición de la aplicación FastAPI de Budgetly (DT9, Req 37.10, 49)."""
# Verificacion de la cache de capas Docker - Laboratorio 8

from fastapi import FastAPI

from app.core.config import Settings, load_settings
from app.core.cors import add_cors
from app.core.error_handlers import register_error_handlers
from app.core.security import Argon2PasswordHasher, PyJwtTokenService
from app.infrastructure.clock import SystemClock
from app.infrastructure.database.engine import (
    create_engine_from_settings,
    create_session_factory,
)
from app.presentation.api.openapi import (
    API_DESCRIPTION,
    API_TITLE,
    API_VERSION,
    OPENAPI_TAGS,
)
from app.presentation.api.router import api_router


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = load_settings() if settings is None else settings

    engine = create_engine_from_settings(settings)
    session_factory = create_session_factory(engine)
    clock = SystemClock()
    password_hasher = Argon2PasswordHasher()
    token_service = PyJwtTokenService(
        secret_key=settings.secret_key,
        algorithm=settings.algorithm,
        expire_minutes=settings.access_token_expire_minutes,
        clock=clock,
    )

    app = FastAPI(
        title=API_TITLE,
        version=API_VERSION,
        description=API_DESCRIPTION,
        openapi_tags=OPENAPI_TAGS,
    )
    app.state.engine = engine
    app.state.session_factory = session_factory
    app.state.clock = clock
    app.state.password_hasher = password_hasher
    app.state.token_service = token_service
    app.state.dummy_password_hash = None

    add_cors(app, settings.cors_origin_list)
    app.include_router(api_router)
    register_error_handlers(app)
    return app


app = create_app()
