"""Repositorio SQLAlchemy de Categorías (Req 40.2, 41.1).

Implementa ``CategoryRepository`` sobre la ``Session`` de la solicitud. Las
Categorías son globales (D4), así que ninguna operación filtra por Propietario.
``add`` y ``update`` hacen ``flush`` sin ``commit`` (DT5). Un Identificador
fuera de rango devuelve ``None`` sin consultar (DT13). ``is_referenced`` busca
Transacciones o Presupuestos de cualquier Usuario (Req 9.2). Una violación de
unicidad del Nombre_Normalizado o de clave foránea se traduce a
``ConflictError`` (Req 7.6, 9.4).
"""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.application.exceptions import ConflictError
from app.domain.entities.category import Category
from app.infrastructure.models.budget import BudgetModel
from app.infrastructure.models.category import CategoryModel
from app.infrastructure.models.transaction import TransactionModel
from app.infrastructure.repositories.ids import is_valid_db_id
from app.infrastructure.repositories.mappers import (
    category_to_entity,
    category_to_model,
)

_NAME_CONFLICT = "Ya existe una categoría con ese nombre."
_REFERENCED_CONFLICT = "La categoría está en uso y no se puede eliminar."


class SqlAlchemyCategoryRepository:
    """Persistencia del catálogo global de Categorías."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, category: Category) -> Category:
        """Persiste una Categoría nueva con ``flush`` (DT5, Req 7.6)."""
        model = category_to_model(category)
        self._session.add(model)
        try:
            self._session.flush()
        except IntegrityError:
            raise ConflictError(_NAME_CONFLICT) from None
        return category_to_entity(model)

    def get_by_id(self, category_id: int) -> Category | None:
        """Devuelve la Categoría con ese Identificador o ``None`` (DT13)."""
        if not is_valid_db_id(category_id):
            return None
        model = self._session.get(CategoryModel, category_id)
        return None if model is None else category_to_entity(model)

    def get_by_normalized_name(self, normalized: str) -> Category | None:
        """Devuelve la Categoría con ese Nombre_Normalizado o ``None`` (Req 7.3)."""
        stmt = select(CategoryModel).where(
            CategoryModel.normalized_name == normalized
        )
        model = self._session.scalars(stmt).first()
        return None if model is None else category_to_entity(model)

    def list_all(self) -> list[Category]:
        """Devuelve todas las Categorías por Nombre_Normalizado (Req 31.1)."""
        stmt = select(CategoryModel).order_by(CategoryModel.normalized_name.asc())
        return [category_to_entity(model) for model in self._session.scalars(stmt)]

    def update(self, category: Category) -> Category:
        """Persiste los cambios de una Categoría con ``flush`` (DT5, Req 7.6)."""
        model = self._session.get(CategoryModel, category.id)
        if model is None:
            raise ConflictError("La categoría que se intenta actualizar no existe.")
        category_to_model(category, model)
        try:
            self._session.flush()
        except IntegrityError:
            raise ConflictError(_NAME_CONFLICT) from None
        return category_to_entity(model)

    def delete(self, category: Category) -> None:
        """Elimina la Categoría con ``flush`` (DT5, Req 9.4)."""
        model = self._session.get(CategoryModel, category.id)
        if model is None:
            return
        self._session.delete(model)
        try:
            self._session.flush()
        except IntegrityError:
            raise ConflictError(_REFERENCED_CONFLICT) from None

    def is_referenced(self, category_id: int) -> bool:
        """Indica si alguna Transacción o Presupuesto usa la Categoría (Req 9.2)."""
        if not is_valid_db_id(category_id):
            return False
        tx_stmt = (
            select(TransactionModel.id)
            .where(TransactionModel.category_id == category_id)
            .limit(1)
        )
        if self._session.scalars(tx_stmt).first() is not None:
            return True
        budget_stmt = (
            select(BudgetModel.id)
            .where(BudgetModel.category_id == category_id)
            .limit(1)
        )
        return self._session.scalars(budget_stmt).first() is not None
