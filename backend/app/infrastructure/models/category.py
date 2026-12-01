"""Modelo ORM de la tabla ``categories`` (Req 6, 7, 42).

``normalized_name`` materializa el Nombre_Normalizado para que la unicidad sea
insensible a mayúsculas y espacios (Req 7.1, 7.3, 7.7). El modelo es distinto
de la entidad ``Category`` del Dominio (Req 39.4).
"""

from sqlalchemy import Boolean, CheckConstraint, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database.base import Base


class CategoryModel(Base):
    """Fila de la tabla ``categories`` (Req 6.1, 42)."""

    __tablename__ = "categories"
    __table_args__ = (
        CheckConstraint("type IN ('INGRESO','GASTO')", name="type_valid"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    normalized_name: Mapped[str] = mapped_column(
        String(50), nullable=False, unique=True
    )
    type: Mapped[str] = mapped_column(String(7), nullable=False)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
