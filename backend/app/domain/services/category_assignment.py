"""Regla de asignación de Categorías (Req 11.3, 11.4, 14.7).

Solo una Categoría_Activa se puede asignar a una Transacción o a un
Presupuesto (D4). ``ensure_assignable_category`` aplica esa regla. El
Caso_de_Uso la llama al crear el recurso y al modificarlo para asignar una
Categoría distinta de la actual (Req 11.3, 11.4, 14.7). Una modificación que
conserva la Categoría actual no la llama, de modo que la Categoría actual se
acepta aunque ya no esté activa (Req 11.5). Por eso ``Transaction`` y
``Budget`` no comprueban el estado activo de su Categoría.

Este módulo solo usa la biblioteca estándar y ``app.domain`` (Req 39.2).
"""

from app.domain.entities.category import Category
from app.domain.exceptions.errors import DomainError, InactiveCategoryError


def ensure_assignable_category(category: Category) -> None:
    """Exige que ``category`` sea una Categoría_Activa (Req 11.3, 11.4, 14.7).

    No devuelve nada si la Categoría se puede asignar. Lanza ``DomainError``
    si ``category`` no es una ``Category`` e ``InactiveCategoryError`` si la
    Categoría no está activa.
    """
    if not isinstance(category, Category):
        raise DomainError("La categoría asignada debe ser una Categoría.")
    if not category.is_active:
        raise InactiveCategoryError(
            "La categoría indicada no está activa y no se puede asignar."
        )
