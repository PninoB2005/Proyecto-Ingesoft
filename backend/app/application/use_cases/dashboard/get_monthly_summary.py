"""Caso_de_Uso GetMonthlySummary: resumen de los 12 meses de un año (Req 34).

Resuelve el año con ``resolve_year`` (D8, Req 32.3) y hace una sola consulta
con las Transacciones del Usuario_Autenticado del 1 de enero al 31 de
diciembre, incluidas las Transacciones_Futuras (D1, Req 12.4, 17.6, 32.1).
Agrupa por mes y calcula cada mes con ``compute_totals``, la misma función
que usa ``GetSummary``, así que cada mes coincide con el resumen de su
Período (Req 34.4). Como los meses forman una partición disjunta del año y el
Balance es aditivo (Req 17.4), la suma de los 12 Balances es el Balance del
año (Req 34.5).

Este módulo solo importa la biblioteca estándar, ``app.domain`` y
``app.application`` (Req 39.3).
"""

from datetime import date

from app.application.dto import MonthlySummaryView
from app.application.ports import Clock
from app.application.services.period_resolution import resolve_year
from app.domain.entities.transaction import Transaction
from app.domain.entities.user import User
from app.domain.repositories.transaction_repository import (
    TransactionFilters,
    TransactionRepository,
)
from app.domain.services.balance import compute_totals


class GetMonthlySummary:
    """Calcula ingresos, gastos y Balance de cada mes de un año."""

    def __init__(self, transactions: TransactionRepository, clock: Clock) -> None:
        self._transactions = transactions
        self._clock = clock

    def execute(self, user: User, year: int | None = None) -> list[MonthlySummaryView]:
        """Devuelve exactamente 12 ``MonthlySummaryView``, meses 1 a 12 (Req 34.1, 34.2).

        Un mes sin Transacciones informa 0.00 en los tres totales (Req 34.3).
        Un ``year`` omitido toma el año de la Fecha_Actual del ``Clock`` (D8).
        Lanza ``PeriodError`` si el año queda fuera de rango.
        """
        resolved_year = resolve_year(self._clock, year)
        filters = TransactionFilters(
            start_date=date(resolved_year, 1, 1),
            end_date=date(resolved_year, 12, 31),
        )
        by_month: dict[int, list[Transaction]] = {m: [] for m in range(1, 13)}
        for tx in self._transactions.list_for_owner(user.id, filters):
            if tx.transaction_date.year == resolved_year:
                by_month[tx.transaction_date.month].append(tx)
        views = []
        for month in range(1, 13):
            income, expense, balance = compute_totals(by_month[month])
            views.append(
                MonthlySummaryView(
                    month=month, income=income, expense=expense, balance=balance
                )
            )
        return views
