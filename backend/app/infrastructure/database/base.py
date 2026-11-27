"""Base declarativa de los modelos ORM (Req 41.1, 43.4).

La convención de nombres da un nombre explícito y estable a cada índice y
restricción, de modo que Alembic genera y compara el esquema sin nombres
anónimos (Req 43.4).

- ``ix``, ``uq``, ``fk`` y ``pk`` solo se aplican cuando la restricción no
  tiene nombre; un nombre explícito como ``uq_budget_owner_category_period``
  o ``ix_transactions_owner_date`` se conserva tal cual.
- ``ck`` envuelve el nombre corto que da el modelo: ``CheckConstraint(...,
  name="amount_positive")`` en ``transactions`` queda como
  ``ck_transactions_amount_positive``. Por eso los modelos deben pasar el
  nombre corto, sin el prefijo ``ck_``.
"""

from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

NAMING_CONVENTION: dict[str, str] = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Clase base de los modelos ORM, distinta de las entidades del Dominio (Req 39.4)."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)
