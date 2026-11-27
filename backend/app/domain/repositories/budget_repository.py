"""Interfaz del Repositorio de Presupuestos (Req 40.1).

``BudgetRepository`` declara solo las operaciones que usan los Casos_de_Uso de
Presupuestos y el Dashboard. Toda lectura filtra por Propietario (Req 13.6,
13.8): ``get_for_owner`` busca por Identificador y Propietario en una sola
consulta, de modo que un Recurso_Ajeno es indistinguible de uno inexistente
(D9).

Los métodos de escritura hacen ``flush`` pero no confirman; el Caso_de_Uso
confirma con ``UnitOfWork.commit()`` (DT5). Un Identificador fuera del rango
de ``INTEGER`` de SQLite (1 a 2^63 − 1) se trata como inexistente sin
consultar la Base_de_Datos (DT13).

Este módulo solo usa la biblioteca estándar y ``app.domain`` (Req 39.2).
"""

from typing import Protocol

from app.domain.entities.budget import Budget
from app.domain.value_objects.period import Period


class BudgetRepository(Protocol):
    """Persistencia de Presupuestos, siempre acotada al Propietario."""

    def add(self, budget: Budget) -> Budget:
        """Persiste un Presupuesto nuevo y lo devuelve con ``id`` y ``created_at``.

        Hace ``flush`` sin ``commit`` (DT5). La violación de
        ``uq_budget_owner_category_period`` se convierte en ``ConflictError``
        (Req 15.6).
        """
        ...

    def get_for_owner(self, owner_id: int, budget_id: int) -> Budget | None:
        """Devuelve el Presupuesto ``budget_id`` si pertenece a ``owner_id``; si no, ``None``.

        Filtra por Identificador y Propietario en una sola consulta, así que
        un Presupuesto ajeno y uno inexistente dan el mismo resultado (D9,
        Req 13.6, 29.9). Un ``budget_id`` fuera de rango devuelve ``None`` sin
        consultar (DT13).
        """
        ...

    def list_for_owner(self, owner_id: int) -> list[Budget]:
        """Devuelve todos los Presupuestos de ``owner_id``.

        Orden por año descendente, mes descendente y luego ``id`` ascendente
        (Req 29.7).
        """
        ...

    def find_slot(self, owner_id: int, category_id: int, period: Period) -> Budget | None:
        """Devuelve el Presupuesto de ``owner_id`` para esa Categoría y Período, o ``None``.

        Como hay a lo sumo uno por espacio (Req 15.7), el resultado es único.
        El Caso_de_Uso decide con ``find_duplicate`` si es un duplicado
        (Req 15.2, 15.3).
        """
        ...

    def update(self, budget: Budget) -> Budget:
        """Persiste los cambios de un Presupuesto existente y lo devuelve.

        Hace ``flush`` sin ``commit`` (DT5) y conserva ``id``, Propietario y
        ``created_at`` (Req 13.5, 1.7). La violación de
        ``uq_budget_owner_category_period`` se convierte en ``ConflictError``
        (Req 15.6).
        """
        ...

    def delete(self, budget: Budget) -> None:
        """Elimina el Presupuesto con ``flush`` sin ``commit`` (DT5).

        No toca las Transacciones (Req 30.5).
        """
        ...
