"""Caso_de_Uso GetBudgetStatus: estado de los Presupuestos del Período (Req 35).

Resuelve el Período con ``resolve_period`` (D8, Req 32.3), toma los
Presupuestos del Usuario_Autenticado (Req 17.6, 32.1) cuyo Período es el
consultado y los ordena por Identificador ascendente (Req 35.1). El
Repositorio no tiene una consulta por Período, así que el filtro se hace
aquí sobre ``list_for_owner``.

Cada Presupuesto se evalúa con ``BudgetEvaluationService``, el mismo que usa
``GET /api/v1/budgets/{budget_id}``, de modo que ambos dan los mismos
valores (Req 16.10, 35.3). El servicio incluye las Transacciones_Futuras del
Período (D1, Req 12.4). El nombre de la Categoría sale de ``list_all``, que
incluye las inactivas (Req 35.2).

Este módulo solo importa la biblioteca estándar, ``app.domain`` y
``app.application`` (Req 39.3).
"""

from app.application.dto import BudgetStatusView
from app.application.ports import Clock
from app.application.services.budget_evaluation_service import BudgetEvaluationService
from app.application.services.period_resolution import resolve_period
from app.domain.entities.user import User
from app.domain.repositories.budget_repository import BudgetRepository
from app.domain.repositories.category_repository import CategoryRepository
from app.domain.value_objects.period import Period


def _fallback_name(category_id: int) -> str:
    """Nombre de respaldo para una Categoría que ya no está en el catálogo.

    No debería ocurrir: la eliminación de una Categoría referenciada se
    rechaza (Req 9.2, 9.4).
    """
    return f"Categoría {category_id}"


class GetBudgetStatus:
    """Lista el estado de los Presupuestos del Usuario_Autenticado en un Período."""

    def __init__(
        self,
        budgets: BudgetRepository,
        categories: CategoryRepository,
        evaluator: BudgetEvaluationService,
        clock: Clock,
    ) -> None:
        self._budgets = budgets
        self._categories = categories
        self._evaluator = evaluator
        self._clock = clock

    def execute(
        self, user: User, month: int | None = None, year: int | None = None
    ) -> list[BudgetStatusView]:
        """Devuelve un ``BudgetStatusView`` por Presupuesto del Período (Req 35.1, 35.2).

        Sin Presupuestos en el Período devuelve una lista vacía (Req 35.4).
        Lanza ``PeriodError`` si el Período queda fuera de rango.
        """
        query = resolve_period(self._clock, month, year)
        period = Period.create(query.month, query.year)
        budgets = sorted(
            (
                budget
                for budget in self._budgets.list_for_owner(user.id)
                if budget.owner_id == user.id and budget.period == period
            ),
            key=lambda budget: budget.id,
        )
        if not budgets:
            return []
        names = {c.id: c.name.value for c in self._categories.list_all()}
        return [
            BudgetStatusView(
                budget=budget,
                category_name=names.get(
                    budget.category_id, _fallback_name(budget.category_id)
                ),
                evaluation=self._evaluator.evaluate(budget),
            )
            for budget in budgets
        ]
