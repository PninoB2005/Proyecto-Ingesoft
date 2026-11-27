"""Motor y fábrica de sesiones SQLAlchemy (Req 41.1, 41.5, 23.9)."""

from typing import Any

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings


def _enable_sqlite_foreign_keys(dbapi_connection: Any, connection_record: Any) -> None:
    """Activa las claves foráneas en cada conexión SQLite nueva (Req 41.5, 42.2)."""
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys=ON")
    finally:
        cursor.close()


def create_engine_from_url(url: str) -> Engine:
    """Crea el motor para ``url``.

    ``hide_parameters=True`` evita que los errores y los registros de SQL
    muestren los valores enlazados, como hashes de contraseña (Req 23.9).
    """
    is_sqlite = make_url(url).get_backend_name() == "sqlite"
    connect_args: dict[str, Any] = {"check_same_thread": False} if is_sqlite else {}
    engine = create_engine(url, connect_args=connect_args, hide_parameters=True)
    if is_sqlite:
        event.listen(engine, "connect", _enable_sqlite_foreign_keys)
    return engine


def create_engine_from_settings(settings: Settings) -> Engine:
    """Crea el motor con ``DATABASE_URL`` de la Configuración (Req 23.2)."""
    return create_engine_from_url(settings.database_url)


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Fábrica de sesiones; ``expire_on_commit=False`` conserva los valores tras ``commit``."""
    return sessionmaker(bind=engine, expire_on_commit=False)
