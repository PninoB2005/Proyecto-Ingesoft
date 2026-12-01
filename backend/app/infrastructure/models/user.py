"""Modelo ORM de la tabla ``users`` (Req 1, 3, 42).

Mapea la tabla ``users`` descrita en *Data Models* de ``design.md``. El modelo
es distinto de la entidad ``User`` del Dominio (Req 39.4); la conversión vive
en ``mappers.py``. ``email`` guarda el Correo_Electrónico ya normalizado, así
que la restricción ``UNIQUE`` refuerza la unicidad por Correo_Electrónico
normalizado (Req 3.4). ``created_at`` toma el instante UTC del ``INSERT``
calculado en Python (Req 1.6).
"""

from datetime import datetime, timezone

from sqlalchemy import Boolean, CheckConstraint, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database.base import Base
from app.infrastructure.database.types import UTCDateTime


def _utc_now() -> datetime:
    """Instante actual con ``tzinfo=UTC`` para el valor por defecto de ``created_at``."""
    return datetime.now(timezone.utc)


class UserModel(Base):
    """Fila de la tabla ``users`` (Req 1.1, 42)."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('USER','ADMIN')", name="role_valid"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(254), nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(5), nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime, nullable=False, default=_utc_now
    )
