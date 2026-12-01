"""Pruebas de la Utilidad_de_Inicialización (Req 25, 44).

Un fixture local migra con Alembic un SQLite en ``tmp_path``, usa
``FakePasswordHasher`` y captura la salida en una lista. Cubren el catálogo de
Categorías_Iniciales (Req 44.2), la idempotencia de la carga (Req 44.5), el
administrador inicial (Req 25.2, 25.5), las variables ausentes (Req 25.6), un
correo inválido (Req 25.4), que la contraseña nunca aparece (Req 25.8) y la
Base_de_Datos sin migrar (Req 44.7).
"""

from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session, sessionmaker

from app.cli.init_data import INITIAL_CATEGORIES, run_init
from app.core.config import InitialAdminSettings
from app.domain.value_objects.category_name import CategoryName
from app.domain.value_objects.enums import MovementType
from app.infrastructure.database.base import Base
from app.infrastructure.models.category import CategoryModel
from app.infrastructure.models.user import UserModel
from tests.fakes import FakePasswordHasher

_ALEMBIC_INI = Path(__file__).resolve().parents[2] / "alembic.ini"
_ADMIN = InitialAdminSettings(
    initial_admin_name="Administrador",
    initial_admin_email="admin@example.com",
    initial_admin_password="super-secreta-123",
)


@pytest.fixture
def session_factory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[sessionmaker[Session]]:
    db_path = tmp_path / "init.db"
    url = "sqlite:///" + str(db_path).replace("\\", "/")
    monkeypatch.setenv("DATABASE_URL", url)
    cfg = Config(str(_ALEMBIC_INI))
    command.upgrade(cfg, "head")
    engine = create_engine(url)
    try:
        yield sessionmaker(bind=engine, expire_on_commit=False)
    finally:
        engine.dispose()


def _collect() -> tuple[list[str], object]:
    lines: list[str] = []
    return lines, lines.append


def _category_count(session_factory: sessionmaker[Session]) -> int:
    with session_factory() as session:
        return session.scalar(select(func.count()).select_from(CategoryModel))


def test_initial_categories_satisfy_req_44_2() -> None:
    # Arrange
    ingresos = [c for c in INITIAL_CATEGORIES if c.type == MovementType.INGRESO]
    gastos = [c for c in INITIAL_CATEGORIES if c.type == MovementType.GASTO]
    normalized = {CategoryName.normalize(c.name) for c in INITIAL_CATEGORIES}

    # Act / Assert
    assert len(ingresos) >= 2
    assert len(gastos) >= 5
    assert len(normalized) == len(INITIAL_CATEGORIES)


def test_first_run_creates_all_and_second_run_keeps_all(
    session_factory: sessionmaker[Session],
) -> None:
    # Arrange
    first_lines, first_out = _collect()
    second_lines, second_out = _collect()
    hasher = FakePasswordHasher()

    # Act
    code_first = run_init(session_factory, _ADMIN, hasher, out=first_out)
    count_after_first = _category_count(session_factory)
    code_second = run_init(session_factory, _ADMIN, hasher, out=second_out)
    count_after_second = _category_count(session_factory)

    # Assert
    assert code_first == 0 and code_second == 0
    assert count_after_first == len(INITIAL_CATEGORIES)
    assert count_after_second == len(INITIAL_CATEGORIES)
    assert f"{len(INITIAL_CATEGORIES)} creada(s)" in " ".join(first_lines)
    assert "0 creada(s)" in " ".join(second_lines)


def test_existing_category_is_left_unchanged(
    session_factory: sessionmaker[Session],
) -> None:
    # Arrange: una Categoría previa " salario " inactiva y de otro tipo.
    with session_factory() as session:
        session.add(
            CategoryModel(
                name="salario",
                normalized_name="salario",
                type="GASTO",
                description="previa",
                is_active=False,
            )
        )
        session.commit()
    lines, out = _collect()

    # Act
    run_init(session_factory, _ADMIN, FakePasswordHasher(), out=out)

    # Assert
    with session_factory() as session:
        stored = session.scalars(
            select(CategoryModel).where(CategoryModel.normalized_name == "salario")
        ).all()
    assert len(stored) == 1
    assert stored[0].type == "GASTO"
    assert stored[0].is_active is False
    assert stored[0].description == "previa"


def test_admin_created_as_active_admin_and_second_run_keeps_one(
    session_factory: sessionmaker[Session],
) -> None:
    # Arrange
    first_lines, first_out = _collect()
    second_lines, second_out = _collect()

    # Act
    run_init(session_factory, _ADMIN, FakePasswordHasher(), out=first_out)
    run_init(session_factory, _ADMIN, FakePasswordHasher(), out=second_out)

    # Assert
    with session_factory() as session:
        admins = session.scalars(
            select(UserModel).where(UserModel.email == "admin@example.com")
        ).all()
    assert len(admins) == 1
    assert admins[0].role == "ADMIN"
    assert admins[0].is_active is True
    assert "creado" in " ".join(first_lines)
    assert "ya está registrado" in " ".join(second_lines)


def test_missing_admin_variables_are_named(
    session_factory: sessionmaker[Session],
) -> None:
    # Arrange: sin leer ningún .env del repositorio (prueba hermética).
    empty_admin = InitialAdminSettings(_env_file=None)
    lines, out = _collect()

    # Act
    code = run_init(session_factory, empty_admin, FakePasswordHasher(), out=out)

    # Assert
    text = " ".join(lines)
    assert code == 0
    assert "INITIAL_ADMIN_NAME" in text
    assert "INITIAL_ADMIN_EMAIL" in text
    assert "INITIAL_ADMIN_PASSWORD" in text


def test_invalid_admin_email_returns_one_and_names_variable(
    session_factory: sessionmaker[Session],
) -> None:
    # Arrange
    bad_admin = InitialAdminSettings(
        initial_admin_name="Administrador",
        initial_admin_email="correo-sin-arroba",
        initial_admin_password="super-secreta-123",
    )
    lines, out = _collect()

    # Act
    code = run_init(session_factory, bad_admin, FakePasswordHasher(), out=out)

    # Assert
    assert code == 1
    assert "INITIAL_ADMIN_EMAIL" in " ".join(lines)
    with session_factory() as session:
        count = session.scalar(select(func.count()).select_from(UserModel))
    assert count == 0


def test_password_never_appears_in_output(
    session_factory: sessionmaker[Session],
) -> None:
    # Arrange
    lines, out = _collect()

    # Act
    run_init(session_factory, _ADMIN, FakePasswordHasher(), out=out)

    # Assert
    assert _ADMIN.initial_admin_password not in " ".join(lines)


def test_unmigrated_database_returns_one_with_hint(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Arrange: Base_de_Datos con el esquema de los modelos pero sin alembic_version.
    db_path = tmp_path / "raw.db"
    url = "sqlite:///" + str(db_path).replace("\\", "/")
    monkeypatch.setenv("DATABASE_URL", url)
    engine = create_engine(url)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    lines, out = _collect()

    # Act
    code = run_init(factory, _ADMIN, FakePasswordHasher(), out=out)
    engine.dispose()

    # Assert
    assert code == 1
    assert "alembic upgrade head" in " ".join(lines)
