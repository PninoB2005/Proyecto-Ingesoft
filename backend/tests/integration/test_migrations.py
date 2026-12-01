"""Pruebas de las migraciones de Alembic (Req 43.2 a 43.5).

Usan ``alembic.config.Config`` sobre ``backend/alembic.ini`` y una Base_de_Datos
SQLite en ``tmp_path`` fijada con ``monkeypatch.setenv("DATABASE_URL", ...)``
(Req 47.6). ``command.upgrade`` crea las cuatro tablas con sus índices,
restricciones ``UNIQUE``, claves foráneas ``RESTRICT`` y ``CHECK``;
``command.check`` no detecta diferencias con los modelos (Req 43.4); y
``command.downgrade`` deja solo ``alembic_version``.
"""

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

_ALEMBIC_INI = Path(__file__).resolve().parents[2] / "alembic.ini"
_EXPECTED_TABLES = {"users", "categories", "transactions", "budgets"}
_EXPECTED_CHECKS = {
    "users": {"ck_users_role_valid"},
    "categories": {"ck_categories_type_valid"},
    "transactions": {"ck_transactions_type_valid", "ck_transactions_amount_positive"},
    "budgets": {
        "ck_budgets_limit_positive",
        "ck_budgets_month_valid",
        "ck_budgets_year_valid",
    },
}


@pytest.fixture
def alembic_config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Config:
    db_path = tmp_path / "migrations.db"
    url = "sqlite:///" + str(db_path).replace("\\", "/")
    monkeypatch.setenv("DATABASE_URL", url)
    cfg = Config(str(_ALEMBIC_INI))
    cfg.attributes["configure_logger"] = False
    return cfg


def _engine(cfg: Config):
    return create_engine(cfg.get_main_option("sqlalchemy.url"))


def test_upgrade_creates_all_tables(alembic_config: Config) -> None:
    # Arrange / Act
    command.upgrade(alembic_config, "head")

    # Assert
    insp = inspect(_engine(alembic_config))
    assert _EXPECTED_TABLES.issubset(set(insp.get_table_names()))


def test_upgrade_creates_indexes_and_unique_constraints(alembic_config: Config) -> None:
    # Arrange / Act
    command.upgrade(alembic_config, "head")

    # Assert
    insp = inspect(_engine(alembic_config))
    tx_indexes = {i["name"] for i in insp.get_indexes("transactions")}
    budget_indexes = {i["name"] for i in insp.get_indexes("budgets")}
    assert {"ix_transactions_owner_date", "ix_transactions_category"} <= tx_indexes
    assert "ix_budgets_owner_period" in budget_indexes
    user_unique = {u["name"] for u in insp.get_unique_constraints("users")}
    budget_unique = {u["name"] for u in insp.get_unique_constraints("budgets")}
    assert "uq_users_email" in user_unique
    assert "uq_budget_owner_category_period" in budget_unique


def test_upgrade_creates_restrict_foreign_keys(alembic_config: Config) -> None:
    # Arrange / Act
    command.upgrade(alembic_config, "head")

    # Assert
    insp = inspect(_engine(alembic_config))
    for table in ("transactions", "budgets"):
        fks = insp.get_foreign_keys(table)
        assert fks, f"{table} debe tener claves foráneas"
        for fk in fks:
            assert fk["options"].get("ondelete") == "RESTRICT"


def test_upgrade_creates_check_constraints(alembic_config: Config) -> None:
    # Arrange / Act
    command.upgrade(alembic_config, "head")

    # Assert: los CHECK aparecen en el SQL de sqlite_master.
    engine = _engine(alembic_config)
    with engine.connect() as conn:
        rows = conn.execute(
            text("SELECT name, sql FROM sqlite_master WHERE type='table'")
        ).all()
    sql_by_table = {name: sql for name, sql in rows}
    for table, checks in _EXPECTED_CHECKS.items():
        for check in checks:
            assert check in sql_by_table[table]


def test_check_detects_no_differences(alembic_config: Config) -> None:
    # Arrange
    command.upgrade(alembic_config, "head")

    # Act / Assert: no lanza error cuando el esquema coincide con los modelos.
    command.check(alembic_config)


def test_downgrade_leaves_only_alembic_version(alembic_config: Config) -> None:
    # Arrange
    command.upgrade(alembic_config, "head")

    # Act
    command.downgrade(alembic_config, "base")

    # Assert
    insp = inspect(_engine(alembic_config))
    assert set(insp.get_table_names()) == {"alembic_version"}
