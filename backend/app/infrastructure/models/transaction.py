"""Modelo ORM de la tabla ``transactions`` (Req 10, 11, 12, 42).

Las claves foráneas usan ``ON DELETE RESTRICT`` (Req 42.2). ``amount_cents``
guarda el Monto como entero de centavos con ``MoneyCents`` (DT1) y
``CHECK (amount_cents > 0)`` refuerza que el Monto sea positivo (Req 42.4).
Los índices ``ix_transactions_owner_date`` e ``ix_transactions_category``
sirven al listado ordenado, los filtros y ``is_referenced`` (Req 42.5, 26.5,
27, 9.2).
"""

from datetime import date, datetime, timezone

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database.base import Base
from app.infrastructure.database.types import DateOnly, MoneyCents, UTCDateTime
from app.domain.value_objects.money import Money


def _utc_now() -> datetime:
    """Instante actual con ``tzinfo=UTC`` para el valor por defecto de ``created_at``."""
    return datetime.now(timezone.utc)


class TransactionModel(Base):
    """Fila de la tabla ``transactions`` (Req 10.1, 42)."""

    __tablename__ = "transactions"
    __table_args__ = (
        CheckConstraint("type IN ('INGRESO','GASTO')", name="type_valid"),
        CheckConstraint("amount_cents > 0", name="amount_positive"),
        Index("ix_transactions_owner_date", "owner_id", "transaction_date"),
        Index("ix_transactions_category", "category_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    owner_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    category_id: Mapped[int] = mapped_column(
        ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False
    )
    type: Mapped[str] = mapped_column(String(7), nullable=False)
    amount_cents: Mapped[Money] = mapped_column(MoneyCents, nullable=False)
    transaction_date: Mapped[date] = mapped_column(DateOnly, nullable=False)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime, nullable=False, default=_utc_now
    )
