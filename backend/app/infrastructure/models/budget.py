"""Modelo ORM de la tabla ``budgets`` (Req 14, 15, 42).

Las claves foráneas usan ``ON DELETE RESTRICT`` (Req 42.2). ``limit_cents``
guarda el Límite como entero de centavos con ``MoneyCents`` (DT1). La
restricción ``uq_budget_owner_category_period`` impide dos Presupuestos del
mismo Propietario, Categoría y Período, pero permite que dos Usuarios distintos
tengan el mismo (Req 15.5, 15.7, 42.3). El índice ``ix_budgets_owner_period``
sirve al listado del Propietario (Req 42.5).
"""

from datetime import datetime, timezone

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database.base import Base
from app.infrastructure.database.types import MoneyCents, UTCDateTime
from app.domain.value_objects.money import Money


def _utc_now() -> datetime:
    """Instante actual con ``tzinfo=UTC`` para el valor por defecto de ``created_at``."""
    return datetime.now(timezone.utc)


class BudgetModel(Base):
    """Fila de la tabla ``budgets`` (Req 14.1, 42)."""

    __tablename__ = "budgets"
    __table_args__ = (
        CheckConstraint("limit_cents > 0", name="limit_positive"),
        CheckConstraint("month BETWEEN 1 AND 12", name="month_valid"),
        CheckConstraint("year BETWEEN 2000 AND 2100", name="year_valid"),
        UniqueConstraint(
            "owner_id",
            "category_id",
            "month",
            "year",
            name="uq_budget_owner_category_period",
        ),
        Index("ix_budgets_owner_period", "owner_id", "year", "month"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    owner_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    category_id: Mapped[int] = mapped_column(
        ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False
    )
    limit_cents: Mapped[Money] = mapped_column(MoneyCents, nullable=False)
    month: Mapped[int] = mapped_column(Integer, nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime, nullable=False, default=_utc_now
    )
