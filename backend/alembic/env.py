"""Entorno de ejecución de Alembic para Budgetly (Req 43.2).

La URL de la Base_de_Datos viene de ``load_settings().database_url``, no de
``alembic.ini`` (Req 43.2). Se importa ``app.infrastructure.models`` para que
``Base.metadata`` quede completo y ``target_metadata`` lo use. ``render_as_batch``
permite a Alembic alterar tablas en SQLite mediante copia y recreación.
"""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

import app.infrastructure.models  # noqa: F401  (completa Base.metadata)
from app.core.config import load_settings
from app.infrastructure.database.base import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# La URL real se fija desde la Configuración, nunca desde alembic.ini (Req 43.2).
config.set_main_option("sqlalchemy.url", load_settings().database_url)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Ejecuta las migraciones en modo offline, emitiendo SQL a la salida."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=True,
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Ejecuta las migraciones con una conexión abierta a la Base_de_Datos."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            render_as_batch=True,
            compare_type=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
