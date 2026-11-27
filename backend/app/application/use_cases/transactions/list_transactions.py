"""Caso_de_Uso ListTransactions: listar las Transacciones propias (Req 26.5, 27).

Este módulo solo importa la biblioteca estándar, ``app.domain`` y
``app.application`` (Req 39.3).
"""

from app.domain.entities.transaction import Transaction
from app.domain.entities.user import User
from app.domain.exceptions.errors import DomainError
from app.domain.repositories.transaction_repository import (
    TransactionFilters,
    TransactionRepository,
)

_INVALID_RANGE = (
    "La fecha inicial del filtro no puede ser posterior a la fecha final."
)


class ListTransactions:
    """Devuelve las Transacciones del Usuario_Autenticado que cumplen los filtros."""

    def __init__(self, transactions: TransactionRepository) -> None:
        self._transactions = transactions

    def execute(self, user: User, filters: TransactionFilters) -> list[Transaction]:
        """Lista las Transacciones de ``user`` (Req 13.6, 26.5, 27.2 a 27.7).

        Si ``start_date`` y ``end_date`` están presentes y ``start_date`` es
        posterior, lanza ``DomainError`` sin consultar el Repositorio
        (Req 27.8). En otro caso delega los filtros (fechas inclusivas, D1) y
        el orden al Repositorio; un ``category_id`` fuera de rango da una
        lista vacía (Req 27.10).
        """
        start, end = filters.start_date, filters.end_date
        if start is not None and end is not None and start > end:
            raise DomainError(_INVALID_RANGE)
        return self._transactions.list_for_owner(user.id, filters)
