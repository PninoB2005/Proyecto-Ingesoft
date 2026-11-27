"""Servicio de aplicación de evaluación del Presupuesto (Req 16.10, 35.3).

``BudgetEvaluationService`` compone el Repositorio de Transacciones con el
servicio de dominio ``budget_evaluation``: recupera las Transacciones ``GASTO``
del Propietario del Presupuesto en su Categoría y su Período, incluidas las
Transacciones_Futuras de ese Período (D1, Req 16.1), calcula el
Gasto_Acumulado con ``accumulate_spent`` y lo evalúa con ``evaluate_budget``.

Es el único punto que evalúa un Presupuesto: los Casos_de_Uso de Presupuestos
(Req 29.6) y el estado de Presupuestos del Dashboard (Req 35.3) lo usan, de
modo que ambos devuelven la misma evaluación (Req 16.10).

Este módulo solo importa la biblioteca estándar, ``app.domain`` y
``app.application`` (Req 39.3).
"""

from app.domain.entities.budget import Budget
from app.domain.repositories.transaction_repository import (
    TransactionFilters,
    TransactionRepository,
)
from app.domain.services.budget_evaluation import (
    BudgetEvaluation,
    accumulate_spent,
    evaluate_budget,
)
from app.domain.value_objects.enums import MovementType


class BudgetEvaluationService:
    """Evalúa Presupuestos con las Transacciones del Repositorio."""

    def __init__(self, transactions: TransactionRepository) -> None:
        self._transactions = transactions

    def evaluate(self, budget: Budget) -> BudgetEvaluation:
        """Devuelve la evaluación de ``budget`` (Req 16.1 a 16.9).

        Pide al Repositorio, una sola vez, las Transacciones del Propietario
        con ``TransactionFilters(type=GASTO, category_id=budget.category_id,
        start_date=period.first_day(), end_date=period.last_day())``.
        ``accumulate_spent`` vuelve a filtrar por tipo, Propietario, Categoría
        y Período como defensa en profundidad. No modifica el Presupuesto ni
        las Transacciones (Req 16.11).

        Lanza ``TypeError`` si ``budget`` no es un ``Budget``.
        """
        if not isinstance(budget, Budget):
            raise TypeError("Solo se puede evaluar un presupuesto.")
        filters = TransactionFilters(
            type=MovementType.GASTO,
            category_id=budget.category_id,
            start_date=budget.period.first_day(),
            end_date=budget.period.last_day(),
        )
        transactions = self._transactions.list_for_owner(budget.owner_id, filters)
        spent = accumulate_spent(budget, transactions)
        return evaluate_budget(budget.limit, spent)
