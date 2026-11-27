"""Caso_de_Uso DeleteBudget: eliminación de un Presupuesto propio (Req 30.4 a 30.6).

La eliminación es permanente y no toca las Transacciones del Propietario
(Req 30.5). Un Presupuesto ajeno, inexistente o ya eliminado produce
``NotFoundError`` (D9, Req 29.9, 30.6).

Este módulo solo importa la biblioteca estándar, ``app.domain`` y
``app.application`` (Req 39.3).
"""

from app.application.exceptions import NotFoundError
from app.application.ports import UnitOfWork
from app.domain.entities.user import User
from app.domain.repositories.budget_repository import BudgetRepository

BUDGET_NOT_FOUND_MESSAGE = "El presupuesto solicitado no existe."


class DeleteBudget:
    """Elimina un Presupuesto del Usuario_Autenticado."""

    def __init__(self, budgets: BudgetRepository, uow: UnitOfWork) -> None:
        self._budgets = budgets
        self._uow = uow

    def execute(self, user: User, budget_id: int) -> None:
        """Elimina el Presupuesto ``budget_id`` de ``user`` y confirma (Req 30.4).

        Lanza ``NotFoundError`` sin ``delete`` ni ``commit`` si no existe o es
        ajeno (Req 13.6, 29.9).
        """
        budget = self._budgets.get_for_owner(user.id, budget_id)
        if budget is None:
            raise NotFoundError(BUDGET_NOT_FOUND_MESSAGE)
        self._budgets.delete(budget)
        self._uow.commit()
