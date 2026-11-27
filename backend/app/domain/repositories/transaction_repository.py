"""Interfaz del Repositorio de Transacciones y sus filtros (Req 40.1, 27.1).

``TransactionFilters`` vive en el Dominio, y no en ``app.application.dto``,
para que este módulo no importe la capa de aplicación (Req 39.2).

``TransactionRepository`` declara solo las operaciones que usan los
Casos_de_Uso de Transacciones, el servicio de evaluación del Presupuesto y el
Dashboard. Toda lectura filtra por Propietario (Req 13.6, 13.8):
``get_for_owner`` busca por Identificador y Propietario en una sola consulta,
de modo que un Recurso_Ajeno es indistinguible de uno inexistente (D9).

Los métodos de escritura hacen ``flush`` pero no confirman; el Caso_de_Uso
confirma con ``UnitOfWork.commit()`` (DT5). Un Identificador fuera del rango
de ``INTEGER`` de SQLite (1 a 2^63 − 1) se trata como inexistente sin
consultar la Base_de_Datos (DT13).

Este módulo solo usa la biblioteca estándar y ``app.domain`` (Req 39.2).
"""

from dataclasses import dataclass
from datetime import date
from typing import Protocol

from app.domain.entities.transaction import Transaction
from app.domain.value_objects.enums import MovementType


@dataclass(frozen=True)
class TransactionFilters:
    """Filtros opcionales del listado de Transacciones (Req 27.1).

    Un campo ``None`` no filtra. ``start_date`` y ``end_date`` son límites
    inclusivos (D1). La validación ``start_date <= end_date`` la hace el
    Caso_de_Uso antes de consultar (Req 27.8).
    """

    type: MovementType | None = None
    category_id: int | None = None
    start_date: date | None = None
    end_date: date | None = None


class TransactionRepository(Protocol):
    """Persistencia de Transacciones, siempre acotada al Propietario."""

    def add(self, tx: Transaction) -> Transaction:
        """Persiste una Transacción nueva y la devuelve con ``id`` y ``created_at``.

        Hace ``flush`` sin ``commit`` (DT5).
        """
        ...

    def get_for_owner(self, owner_id: int, tx_id: int) -> Transaction | None:
        """Devuelve la Transacción ``tx_id`` si pertenece a ``owner_id``; si no, ``None``.

        Filtra por Identificador y Propietario en una sola consulta, así que
        una Transacción ajena y una inexistente dan el mismo resultado (D9,
        Req 13.6, 13.7). Un ``tx_id`` fuera de rango devuelve ``None`` sin
        consultar (DT13).
        """
        ...

    def list_for_owner(self, owner_id: int, filters: TransactionFilters) -> list[Transaction]:
        """Devuelve las Transacciones de ``owner_id`` que cumplen ``filters``.

        Aplica ``type``, ``category_id``, ``start_date`` y ``end_date``
        (fechas inclusivas, D1; Req 27.2 a 27.6) e incluye Transacciones_Futuras.
        Orden por ``transaction_date`` descendente y luego ``id`` descendente
        (Req 26.5). Un ``category_id`` fuera de rango produce una lista vacía
        (Req 27.10, DT13).
        """
        ...

    def update(self, tx: Transaction) -> Transaction:
        """Persiste los cambios de una Transacción existente y la devuelve.

        Hace ``flush`` sin ``commit`` (DT5) y conserva ``id``, Propietario y
        ``created_at`` (Req 13.5, 1.7).
        """
        ...

    def delete(self, tx: Transaction) -> None:
        """Elimina la Transacción con ``flush`` sin ``commit`` (DT5)."""
        ...
