"""Caso_de_Uso GetSummary: resumen del Período del Dashboard (Req 32).

Resuelve el Período con ``resolve_period`` (D8, Req 32.3), pide al
Repositorio solo las Transacciones del Usuario_Autenticado con Fecha_de_Transacción
dentro del Período, incluidas las Transacciones_Futuras (D1, Req 12.4,
17.6, 32.1), y calcula los totales con ``compute_totals`` (Req 32.6). Sin
Transacciones, los tres totales son 0.00 (Req 32.7).

Este módulo solo importa la biblioteca estándar, ``app.domain`` y
``app.application`` (Req 39.3).
"""

from app.application.dto import SummaryView
from app.application.ports import Clock
from app.application.services.period_resolution import resolve_period
from app.domain.entities.user import User
from app.domain.repositories.transaction_repository import (
    TransactionFilters,
    TransactionRepository,
)
from app.domain.services.balance import compute_totals
from app.domain.value_objects.period import Period


class GetSummary:
    """Calcula ingresos, gastos y Balance del Usuario_Autenticado en un Período."""

    def __init__(self, transactions: TransactionRepository, clock: Clock) -> None:
        self._transactions = transactions
        self._clock = clock

    def execute(
        self, user: User, month: int | None = None, year: int | None = None
    ) -> SummaryView:
        """Devuelve el ``SummaryView`` del Período de ``user`` (Req 32.6, 32.7).

        Un ``month`` o ``year`` omitido toma el valor de la Fecha_Actual del
        ``Clock`` (D8). Lanza ``PeriodError`` si el Período queda fuera de
        rango.
        """
        query = resolve_period(self._clock, month, year)
        period = Period.create(query.month, query.year)
        filters = TransactionFilters(
            start_date=period.first_day(), end_date=period.last_day()
        )
        transactions = self._transactions.list_for_owner(user.id, filters)
        income, expense, balance = compute_totals(transactions)
        return SummaryView(
            month=query.month,
            year=query.year,
            income=income,
            expense=expense,
            balance=balance,
        )
