"""Configuración compartida de las pruebas (Req 47.5 a 47.8).

Al importarse, este módulo sobrescribe en ``os.environ`` las variables que lee
la Configuración, de modo que ninguna prueba toque un ``.env`` del repositorio
ni la Base_de_Datos_de_Desarrollo (``backend/budgetly.db``), y elimina las
``INITIAL_ADMIN_*`` para que la Utilidad_de_Inicialización no vea un
administrador por accidente (Req 47.6, 47.8).

El fixture ``db_session`` crea un SQLite en un archivo dentro de ``tmp_path``,
aplica ``Base.metadata.create_all`` y libera el motor al terminar, de modo que
cada prueba parte de un esquema nuevo y vacío (Req 47.5, 47.7).
"""

import os
import tempfile
from collections.abc import Iterator
from pathlib import Path

import pytest

# Configuración de prueba fijada antes de importar cualquier módulo que lea la
# Configuración. El ``SECRET_KEY`` tiene 32 o más caracteres (Req 23.3).
_TEST_DB_DIR = tempfile.mkdtemp(prefix="budgetly-test-env-")
os.environ["SECRET_KEY"] = "clave-de-prueba-con-mas-de-32-caracteres-para-tests"
os.environ["DATABASE_URL"] = "sqlite:///" + str(
    Path(_TEST_DB_DIR, "env-placeholder.db")
).replace("\\", "/")
os.environ["ALGORITHM"] = "HS256"
os.environ["ACCESS_TOKEN_EXPIRE_MINUTES"] = "30"
os.environ["CORS_ORIGINS"] = "http://localhost:5173"
for _var in ("INITIAL_ADMIN_NAME", "INITIAL_ADMIN_EMAIL", "INITIAL_ADMIN_PASSWORD"):
    os.environ.pop(_var, None)

from datetime import date  # noqa: E402

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

import app.infrastructure.models  # noqa: E402,F401  (completa Base.metadata)
from app.core.config import Settings  # noqa: E402
from app.infrastructure.database.base import Base  # noqa: E402
from app.infrastructure.database.engine import (  # noqa: E402
    create_engine_from_url,
    create_session_factory,
)
from app.main import create_app  # noqa: E402
from app.presentation.api.dependencies.services import (  # noqa: E402
    get_clock,
    get_password_hasher,
)
from tests.fakes import FakePasswordHasher, FixedClock  # noqa: E402

TEST_TODAY = date(2025, 6, 15)


@pytest.fixture
def db_session(tmp_path: Path) -> Iterator[Session]:
    """Sesión SQLAlchemy sobre un SQLite temporal con el esquema creado.

    La Base_de_Datos_de_Pruebas vive en ``tmp_path``, así que nunca coincide
    con ``backend/budgetly.db`` (Req 47.7). El motor se libera al terminar
    (Req 47.5).
    """
    db_path = tmp_path / "test.db"
    url = "sqlite:///" + str(db_path).replace("\\", "/")
    engine = create_engine_from_url(url)
    Base.metadata.create_all(engine)
    session_factory = create_session_factory(engine)
    session = session_factory()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    db_path = tmp_path / "api.db"
    url = "sqlite:///" + str(db_path).replace("\\", "/")
    return Settings(
        _env_file=None,
        database_url=url,
        secret_key="clave-de-prueba-con-mas-de-32-caracteres-api",
        algorithm="HS256",
        access_token_expire_minutes=30,
        cors_origins="http://localhost:5173",
    )


@pytest.fixture
def app(settings: Settings):
    application = create_app(settings)
    Base.metadata.create_all(application.state.engine)
    application.dependency_overrides[get_clock] = lambda: FixedClock(TEST_TODAY)
    application.dependency_overrides[get_password_hasher] = FakePasswordHasher
    try:
        yield application
    finally:
        application.dependency_overrides.clear()
        application.state.engine.dispose()


@pytest.fixture
def client(app) -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


def register_and_login(
    client: TestClient,
    email: str = "user@example.com",
    password: str = "contrasena-123",
    name: str = "Usuario",
) -> dict[str, str]:
    client.post(
        "/api/v1/auth/register",
        json={"name": name, "email": email, "password": password},
    )
    response = client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def user_headers(client: TestClient) -> dict[str, str]:
    return register_and_login(client)


@pytest.fixture
def admin_headers(app, client: TestClient) -> dict[str, str]:
    from app.application.use_cases.auth.create_initial_admin import CreateInitialAdmin
    from app.infrastructure.database.unit_of_work import SqlAlchemyUnitOfWork
    from app.infrastructure.repositories.sqlalchemy_user_repository import (
        SqlAlchemyUserRepository,
    )

    email, password = "admin@example.com", "admin-secreta-123"
    with app.state.session_factory() as session:
        CreateInitialAdmin(
            SqlAlchemyUserRepository(session),
            FakePasswordHasher(),
            SqlAlchemyUnitOfWork(session),
        ).execute(name="Administrador", email=email, password=password)
    response = client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def create_category(
    client: TestClient,
    admin_headers: dict[str, str],
    name: str,
    type_: str = "GASTO",
) -> int:
    response = client.post(
        "/api/v1/categories",
        headers=admin_headers,
        json={"name": name, "type": type_, "description": None},
    )
    return response.json()["id"]
