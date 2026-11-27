"""Caso_de_Uso GetExpensesByCategory: gastos del Período por Categoría (Req 33).

Resuelve el Período con ``resolve_period`` (D8, Req 32.3) y pide al
Repositorio las Transacciones ``GASTO`` del Usuario_Autenticado en el
Período, incluidas las Transacciones_Futuras (D1, Req 12.4, 17.6, 32.1).
Agrupa por Categoría, activa o inactiva (Req 33.1), y toma el nombre de
``list_all``, que incluye las inactivas (Req 33.2).

Los totales se suman con ``Decimal`` en un contexto de precisión 50, así que
son exactos y su suma es igual al total de gastos de ``compute_totals``, el
mismo que informa ``GetSummary`` (Req 33.5). El porcentaje es
``total × 100 / total_gastos`` redondeado a 0.01 con ``ROUND_HALF_UP``
(Req 33.3); los porcentajes redondeados no tienen por qué sumar 100.

Este módulo solo importa la biblioteca estándar, ``app.domain`` y
``app.application`` (Req 39.3).
"""

from decimal import ROUND_HALF_UP, Decimal, localcontext

from app.application.dto import CategoryExpenseView
from app.application.ports import Clock
from app.application.services.period_resolution import resolve_period
from app.domain.entities.user import User
from app.domain.repositories.category_repository import CategoryRepository
from app.domain.repositories.transaction_repository import (
    TransactionFilters,
    TransactionRepository,
)
from app.domain.services.balance import compute_totals
from app.domain.value_objects.enums import MovementType
from app.domain.value_objects.period import Period

_CENT = Decimal("0.01")
_ZERO = Decimal("0.00")
_HUNDRED = Decimal("100")
_PRECISION = 50


def _fallback_name(category_id: int) -> str:
    """Nombre de respaldo para una Categoría que ya no está en el catálogo.

    No debería ocurrir: la eliminación de una Categoría referenciada se
    rechaza (Req 9.2, 9.4).
    """
    return f"Categoría {category_id}"


class GetExpensesByCategory:
    """Agrupa los gastos del Usuario_Autenticado en un Período por Categoría."""

    def __init__(
        self,
        transactions: TransactionRepository,
        categories: CategoryRepository,
        clock: Clock,
    ) -> None:
        self._transactions = transactions
        self._categories = categories
        self._clock = clock

    def execute(
        self, user: User, month: int | None = None, year: int | None = None
    ) -> list[CategoryExpenseView]:
        """Devuelve un ``CategoryExpenseView`` por Categoría con gastos (Req 33.1, 33.2).

        Orden por total descendente y, a igual total, por Identificador de
        Categoría ascendente (Req 33.4). Sin gastos en el Período devuelve una
        lista vacía (Req 33.6). Lanza ``PeriodError`` si el Período queda
        fuera de rango.
        """
        query = resolve_period(self._clock, month, year)
        period = Period.create(query.month, query.year)
        filters = TransactionFilters(
            type=MovementType.GASTO,
            start_date=period.first_day(),
            end_date=period.last_day(),
        )
        expenses = [
            tx
            for tx in self._transactions.list_for_owner(user.id, filters)
            if tx.type == MovementType.GASTO
        ]
        if not expenses:
            return []
        total_expense = compute_totals(expenses)[1]
        names = {c.id: c.name.value for c in self._categories.list_all()}
        with localcontext() as ctx:
            ctx.prec = _PRECISION
            totals: dict[int, Decimal] = {}
            for tx in expenses:
                totals[tx.category_id] = (
                    totals.get(tx.category_id, _ZERO) + tx.amount.amount
                )
            views = [
                CategoryExpenseView(
                    category_id=category_id,
                    name=names.get(category_id, _fallback_name(category_id)),
                    total=total.quantize(_CENT, rounding=ROUND_HALF_UP),
                    percentage=(total * _HUNDRED / total_expense).quantize(
                        _CENT, rounding=ROUND_HALF_UP
                    ),
                )
                for category_id, total in totals.items()
            ]
        views.sort(key=lambda view: (-view.total, view.category_id))
        return views
