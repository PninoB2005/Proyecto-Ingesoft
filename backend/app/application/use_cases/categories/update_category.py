"""Caso_de_Uso UpdateCategory: modificación de una Categoría (Req 31.5, 7.4, 9.5).

Pasos:

1. ``get_by_id``; si no existe, ``NotFoundError`` (Req 31.8).
2. Guarda el Tipo_de_Movimiento anterior y aplica ``Category.update`` sobre una
   copia de trabajo, de modo que un rechazo deja sin cambios la Categoría
   leída (Req 6, 31.10, 7.4, 9.5).
3. ``get_by_normalized_name`` con el nuevo Nombre_Normalizado: si pertenece a
   otra Categoría, ``ConflictError`` (Req 7.4); si es el de la misma, se
   acepta (Req 7.5).
4. Si el tipo cambia y ``is_referenced`` es verdadero, ``ConflictError``
   (Req 9.5); sin referencias, el tipo nuevo se persiste (Req 9.6).
5. ``update`` y ``uow.commit()`` (DT5, Req 41.3). El Identificador se conserva
   (Req 8.3) y las Transacciones y Presupuestos no se tocan (Req 8.4).

Este módulo solo usa la biblioteca estándar, ``app.domain`` y
``app.application`` (Req 39.3).
"""

import copy

from app.application.dto import CategoryCommand
from app.application.exceptions import ConflictError, NotFoundError
from app.application.ports import UnitOfWork
from app.application.use_cases.categories.create_category import (
    DUPLICATE_CATEGORY_MESSAGE,
)
from app.application.use_cases.categories.get_category import (
    CATEGORY_NOT_FOUND_MESSAGE,
)
from app.domain.entities.category import Category
from app.domain.repositories.category_repository import CategoryRepository

TYPE_CHANGE_IN_USE_MESSAGE = (
    "No se puede cambiar el tipo de movimiento de una categoría que está en uso."
)


class UpdateCategory:
    """Reemplaza nombre, tipo, descripción y estado activo (Req 31.5)."""

    def __init__(self, categories: CategoryRepository, uow: UnitOfWork) -> None:
        self._categories = categories
        self._uow = uow

    def execute(self, category_id: int, cmd: CategoryCommand) -> Category:
        """Modifica, persiste y confirma la Categoría; la devuelve modificada.

        Lanza ``NotFoundError`` si no existe, las excepciones de
        ``Category.update`` si los datos incumplen el Requirement 6 y
        ``ConflictError`` por nombre duplicado o cambio de tipo en uso.
        """
        current = self._categories.get_by_id(category_id)
        if current is None:
            raise NotFoundError(CATEGORY_NOT_FOUND_MESSAGE)
        previous_type = current.type
        candidate = copy.deepcopy(current)
        candidate.update(
            name=cmd.name,
            type=cmd.type,
            description=cmd.description,
            is_active=cmd.is_active,
        )
        same_name = self._categories.get_by_normalized_name(candidate.normalized_name)
        if same_name is not None and same_name.id != current.id:
            raise ConflictError(DUPLICATE_CATEGORY_MESSAGE)
        if candidate.type != previous_type and self._categories.is_referenced(
            current.id
        ):
            raise ConflictError(TYPE_CHANGE_IN_USE_MESSAGE)
        updated = self._categories.update(candidate)
        self._uow.commit()
        return updated
