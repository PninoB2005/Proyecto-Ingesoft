"""Caso_de_Uso ListCategories: catálogo completo de Categorías (Req 31.1).

Devuelve todas las Categorías, activas e inactivas, en el orden del
Repositorio (Nombre_Normalizado ascendente). Las Categorías son globales (D4),
así que cualquier Usuario_Autenticado ve el mismo catálogo.

Este módulo solo importa ``app.domain`` (Req 39.3).
"""

from app.domain.entities.category import Category
from app.domain.repositories.category_repository import CategoryRepository


class ListCategories:
    """Lista el catálogo global de Categorías (Req 31.1, 8.2)."""

    def __init__(self, categories: CategoryRepository) -> None:
        self._categories = categories

    def execute(self) -> list[Category]:
        """Devuelve todas las Categorías en el orden de ``list_all`` (Req 31.1)."""
        return self._categories.list_all()
