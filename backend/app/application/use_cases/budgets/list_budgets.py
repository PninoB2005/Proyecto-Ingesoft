"""Caso_de_Uso ListBudgets: listado de Presupuestos propios (Req 29.6, 29.7).

Este módulo solo importa la biblioteca estándar, ``app.domain`` y
``app.application`` (Req 39.3).
"""

from app.application.dto import BudgetView
from app.application.services.budget_evaluation_service import BudgetEvaluationService
from app.domain.entities.user import User
from app.domain.repositories.budget_repository import BudgetRepository


class ListBudgets:
    """Lista los Presupuestos del Usuario_Autenticado con su evaluación."""

    def __init__(
        self, budgets: BudgetRepository, evaluator: BudgetEvaluationService
    ) -> None:
        self._budgets = budgets
        self._evaluator = evaluator

    def execute(self, user: User) -> list[BudgetView]:
        """Devuelve los Presupuestos de ``user`` con su evaluación (Req 29.6).

        Solo incluye los Presupuestos propios (Req 13.8) y conserva el orden
        del Repositorio: año y mes descendentes e Identificador ascendente
        (Req 29.7).
        """
        return [
            BudgetView(budget=budget, evaluation=self._evaluator.evaluate(budget))
            for budget in self._budgets.list_for_owner(user.id)
        ]
