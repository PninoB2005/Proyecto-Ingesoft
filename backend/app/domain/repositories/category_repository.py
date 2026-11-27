"""Interfaz del Repositorio de Categorías (Req 40.1).

``CategoryRepository`` declara solo las operaciones que usan los Casos_de_Uso
de Categorías, Transacciones, Presupuestos, Dashboard y la carga de
Categorías_Iniciales. Las Categorías son globales (D4), así que ninguna
operación filtra por Propietario.

Los métodos de escritura hacen ``flush`` pero no confirman; el Caso_de_Uso
confirma con ``UnitOfWork.commit()`` (DT5). Un Identificador fuera del rango
de ``INTEGER`` de SQLite (1 a 2^63 − 1) se trata como inexistente sin
consultar la Base_de_Datos (DT13).

Este módulo solo usa la biblioteca estándar y ``app.domain`` (Req 39.2).
"""

from typing import Protocol

from app.domain.entities.category import Category


class CategoryRepository(Protocol):
    """Persistencia del catálogo global de Categorías."""

    def add(self, category: Category) -> Category:
        """Persiste una Categoría nueva y la devuelve con ``id`` asignado.

        Hace ``flush`` sin ``commit`` (DT5). Una violación de unicidad del
        Nombre_Normalizado se convierte en ``ConflictError`` (Req 7.6).
        """
        ...

    def get_by_id(self, category_id: int) -> Category | None:
        """Devuelve la Categoría con ese Identificador o ``None`` si no existe.

        Un Identificador fuera de rango devuelve ``None`` sin consultar (DT13).
        """
        ...

    def get_by_normalized_name(self, normalized: str) -> Category | None:
        """Devuelve la Categoría con ese Nombre_Normalizado o ``None`` (Req 7.3, 7.4).

        Busca entre Categorías de cualquier Tipo_de_Movimiento y estado.
        """
        ...

    def list_all(self) -> list[Category]:
        """Devuelve todas las Categorías, activas e inactivas.

        Orden por Nombre_Normalizado ascendente (Req 31.1).
        """
        ...

    def update(self, category: Category) -> Category:
        """Persiste los cambios de una Categoría existente y la devuelve.

        Hace ``flush`` sin ``commit`` (DT5) y conserva el Identificador
        (Req 8.3). Una violación de unicidad del Nombre_Normalizado se
        convierte en ``ConflictError`` (Req 7.6).
        """
        ...

    def delete(self, category: Category) -> None:
        """Elimina la Categoría con ``flush`` sin ``commit`` (DT5).

        Una violación de clave foránea (Categoría referenciada) se convierte
        en ``ConflictError`` (Req 9.4).
        """
        ...

    def is_referenced(self, category_id: int) -> bool:
        """Indica si alguna Transacción o algún Presupuesto usa la Categoría (Req 9.2).

        Considera los registros de cualquier Usuario. Lo usan la eliminación
        (Req 9.2) y el cambio de Tipo_de_Movimiento (Req 9.5).
        """
        ...
