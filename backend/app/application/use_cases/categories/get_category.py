"""Caso_de_Uso GetCategory: una Categoría por su Identificador (Req 31.2, 31.8).

Este módulo solo importa ``app.domain`` y ``app.application`` (Req 39.3).
"""

from app.application.exceptions import NotFoundError
from app.domain.entities.category import Category
from app.domain.repositories.category_repository import CategoryRepository

CATEGORY_NOT_FOUND_MESSAGE = "La categoría solicitada no existe."


class GetCategory:
    """Consulta una Categoría del catálogo global (Req 31.2)."""

    def __init__(self, categories: CategoryRepository) -> None:
        self._categories = categories

    def execute(self, category_id: int) -> Category:
        """Devuelve la Categoría o lanza ``NotFoundError`` si no existe (Req 31.8)."""
        category = self._categories.get_by_id(category_id)
        if category is None:
            raise NotFoundError(CATEGORY_NOT_FOUND_MESSAGE)
        return category
