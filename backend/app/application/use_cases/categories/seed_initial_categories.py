"""Caso_de_Uso SeedInitialCategories: carga de Categorías_Iniciales (Req 44).

Para cada semilla calcula el Nombre_Normalizado con ``CategoryName.normalize``
y lo busca con ``get_by_normalized_name``:

- Si ya existe una Categoría con ese nombre, la conserva sin cambios aunque
  esté inactiva o tenga otro Tipo_de_Movimiento, y la cuenta como conservada
  (Req 44.4).
- Si no existe, la crea con ``Category.create`` (Categoría_Activa, Req 44.3,
  6.3) y llama a ``add``.
- Si dos semillas de la misma llamada tienen el mismo Nombre_Normalizado, solo
  se crea la primera; las siguientes se cuentan como conservadas.

Al final hace un único ``uow.commit()``, también cuando no creó ninguna
Categoría, y devuelve ``SeedCategoriesResult(created, kept)`` para que la
Utilidad_de_Inicialización informe ambos números (Req 44.6, DT5). Repetir la
carga produce el mismo catálogo que una sola ejecución (Req 44.5). Si una
semilla es inválida, se propaga la excepción del Dominio antes del
``commit``.

Este módulo solo importa ``app.domain`` y ``app.application`` (Req 39.3).
"""

from collections.abc import Iterable

from app.application.dto import CategorySeed, SeedCategoriesResult
from app.application.ports import UnitOfWork
from app.domain.entities.category import Category
from app.domain.repositories.category_repository import CategoryRepository
from app.domain.value_objects.category_name import CategoryName


class SeedInitialCategories:
    """Crea las Categorías_Iniciales que faltan y conserva las existentes."""

    def __init__(self, categories: CategoryRepository, uow: UnitOfWork) -> None:
        self._categories = categories
        self._uow = uow

    def execute(self, seeds: Iterable[CategorySeed]) -> SeedCategoriesResult:
        """Carga ``seeds`` de forma idempotente y devuelve los conteos (Req 44.5)."""
        created = 0
        kept = 0
        seen: set[str] = set()
        for seed in seeds:
            normalized = CategoryName.normalize(seed.name)
            if normalized in seen:
                kept += 1
                continue
            seen.add(normalized)
            if self._categories.get_by_normalized_name(normalized) is not None:
                kept += 1
                continue
            category = Category.create(
                name=seed.name, type=seed.type, description=seed.description
            )
            self._categories.add(category)
            created += 1
        self._uow.commit()
        return SeedCategoriesResult(created=created, kept=kept)
