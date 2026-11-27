"""Caso_de_Uso CreateCategory: alta de una Categoría (Req 31.4, 7.3, 8.2).

Pasos: ``Category.create`` valida las reglas del Dominio (Req 6, 31.10) y deja
la Categoría activa (Req 6.3); ``get_by_normalized_name`` rechaza un
Nombre_Normalizado ya usado por una Categoría de cualquier tipo con
``ConflictError`` sin llamar a ``add`` (Req 7.3); si no, ``add`` y
``uow.commit()`` (DT5, Req 41.3). ``cmd.is_active`` se ignora: una Categoría
nueva siempre es activa (Req 6.3, 31.3).

Este módulo solo importa ``app.domain`` y ``app.application`` (Req 39.3).
"""

from app.application.dto import CategoryCommand
from app.application.exceptions import ConflictError
from app.application.ports import UnitOfWork
from app.domain.entities.category import Category
from app.domain.repositories.category_repository import CategoryRepository

DUPLICATE_CATEGORY_MESSAGE = "Ya existe una categoría con ese nombre."


class CreateCategory:
    """Crea una Categoría del catálogo global (Req 31.4)."""

    def __init__(self, categories: CategoryRepository, uow: UnitOfWork) -> None:
        self._categories = categories
        self._uow = uow

    def execute(self, cmd: CategoryCommand) -> Category:
        """Crea, persiste y confirma la Categoría; la devuelve con ``id``.

        Lanza las excepciones de ``Category.create`` si los datos incumplen el
        Requirement 6 y ``ConflictError`` si el Nombre_Normalizado ya existe.
        """
        category = Category.create(
            name=cmd.name, type=cmd.type, description=cmd.description
        )
        if self._categories.get_by_normalized_name(category.normalized_name) is not None:
            raise ConflictError(DUPLICATE_CATEGORY_MESSAGE)
        created = self._categories.add(category)
        self._uow.commit()
        return created
