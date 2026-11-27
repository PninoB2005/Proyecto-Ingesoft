"""Caso_de_Uso GetBudget: consulta de un Presupuesto propio (Req 29.8, 29.9).

Un Presupuesto ajeno y uno inexistente producen el mismo ``NotFoundError``
(D9, Req 13.6).

Este módulo solo importa la biblioteca estándar, ``app.domain`` y
``app.application`` (Req 39.3).
"""

from app.application.dto import BudgetView
from app.application.exceptions import NotFoundError
from app.application.services.budget_evaluation_service import BudgetEvaluationService
from app.domain.entities.user import User
from app.domain.repositories.budget_repository import BudgetRepository

BUDGET_NOT_FOUND_MESSAGE = "El presupuesto solicitado no existe."


class GetBudget:
    """Devuelve un Presupuesto del Usuario_Autenticado con su evaluación."""

    def __init__(
        self, budgets: BudgetRepository, evaluator: BudgetEvaluationService
    ) -> None:
        self._budgets = budgets
        self._evaluator = evaluator

    def execute(self, user: User, budget_id: int) -> BudgetView:
        """Devuelve el Presupuesto ``budget_id`` de ``user`` (Req 29.8).

        Lanza ``NotFoundError`` si no existe o es ajeno (Req 29.9, D9).
        """
        budget = self._budgets.get_for_owner(user.id, budget_id)
        if budget is None:
            raise NotFoundError(BUDGET_NOT_FOUND_MESSAGE)
        return BudgetView(budget=budget, evaluation=self._evaluator.evaluate(budget))
