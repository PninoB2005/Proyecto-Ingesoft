"""Caso_de_Uso DeleteCategory: eliminación de una Categoría sin uso (Req 9, 31.6).

Pasos: ``get_by_id`` o ``NotFoundError`` (Req 31.8); si ``is_referenced`` es
verdadero (Transacciones o Presupuestos de cualquier Usuario), ``ConflictError``
sin llamar a ``delete`` (Req 9.2). El ``message`` no menciona Usuarios,
cantidades de referencias ni Montos, y no contiene dígitos (Req 9.3). Si no
hay referencias, ``delete`` y ``uow.commit()`` (Req 9.1, DT5, Req 41.3).

Este módulo solo importa ``app.domain`` y ``app.application`` (Req 39.3).
"""

from app.application.exceptions import ConflictError, NotFoundError
from app.application.ports import UnitOfWork
from app.application.use_cases.categories.get_category import (
    CATEGORY_NOT_FOUND_MESSAGE,
)
from app.domain.repositories.category_repository import CategoryRepository

CATEGORY_IN_USE_MESSAGE = (
    "La categoría está en uso y no se puede eliminar. Puede desactivarla."
)


class DeleteCategory:
    """Elimina de forma permanente una Categoría sin referencias (Req 9.1)."""

    def __init__(self, categories: CategoryRepository, uow: UnitOfWork) -> None:
        self._categories = categories
        self._uow = uow

    def execute(self, category_id: int) -> None:
        """Elimina y confirma, o lanza ``NotFoundError`` o ``ConflictError``."""
        category = self._categories.get_by_id(category_id)
        if category is None:
            raise NotFoundError(CATEGORY_NOT_FOUND_MESSAGE)
        if self._categories.is_referenced(category.id):
            raise ConflictError(CATEGORY_IN_USE_MESSAGE)
        self._categories.delete(category)
        self._uow.commit()
