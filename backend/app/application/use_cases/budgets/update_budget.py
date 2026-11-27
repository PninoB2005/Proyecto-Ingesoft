"""Caso_de_Uso UpdateBudget: modificación de un Presupuesto propio (Req 14, 15, 30).

Reemplaza Categoría, Límite y Período (Req 30.1) y conserva Identificador,
Propietario y Fecha_de_Creación (Req 13.5). Los cambios se aplican sobre una
copia de trabajo: si una regla o la unicidad rechazan la modificación, el
Presupuesto leído queda sin cambios y no se llama a ``update`` ni a
``commit`` (Req 15.3, 15.4).

Este módulo solo importa la biblioteca estándar, ``app.domain`` y
``app.application`` (Req 39.3).
"""

from dataclasses import replace

from app.application.dto import BudgetCommand, BudgetView
from app.application.exceptions import ConflictError, NotFoundError
from app.application.ports import UnitOfWork
from app.application.services.budget_evaluation_service import BudgetEvaluationService
from app.domain.entities.user import User
from app.domain.exceptions.errors import DomainError
from app.domain.repositories.budget_repository import BudgetRepository
from app.domain.repositories.category_repository import CategoryRepository
from app.domain.services.budget_uniqueness import find_duplicate
from app.domain.services.category_assignment import ensure_assignable_category
from app.domain.value_objects.money import Money
from app.domain.value_objects.period import Period

BUDGET_NOT_FOUND_MESSAGE = "El presupuesto solicitado no existe."
CATEGORY_NOT_FOUND_MESSAGE = "La categoría indicada para el presupuesto no existe."
DUPLICATE_BUDGET_MESSAGE = (
    "Ya existe un presupuesto para esa categoría en ese período."
)


class UpdateBudget:
    """Modifica un Presupuesto del Usuario_Autenticado (Req 30.1)."""

    def __init__(
        self,
        budgets: BudgetRepository,
        categories: CategoryRepository,
        evaluator: BudgetEvaluationService,
        uow: UnitOfWork,
    ) -> None:
        self._budgets = budgets
        self._categories = categories
        self._evaluator = evaluator
        self._uow = uow

    def execute(self, user: User, budget_id: int, command: BudgetCommand) -> BudgetView:
        """Modifica el Presupuesto ``budget_id`` de ``user`` con ``command``.

        Pasos y excepciones, en este orden:

        1. ``get_for_owner``: ``NotFoundError`` si no existe o es ajeno
           (Req 13.6, 29.9, D9).
        2. Categoría por Identificador; ``DomainError`` si no existe (Req 14.5).
        3. Solo si la Categoría cambia, ``ensure_assignable_category``:
           ``InactiveCategoryError`` (Req 14.7). La Categoría actual se acepta
           aunque ya no esté activa, como en Req 11.5.
        4. ``Money.positive`` (``MoneyError``, Req 14.2) y ``Period.create``
           (``PeriodError``, Req 14.4).
        5. ``Budget.update`` sobre una copia: ``CategoryTypeMismatchError``
           para ``INGRESO`` (Req 14.6).
        6. ``find_slot`` y ``find_duplicate``: ``ConflictError`` sin ``update``
           ni ``commit`` si el espacio es de otro Presupuesto; el espacio del
           propio Presupuesto se acepta (Req 15.3).
        7. ``update``, ``commit`` y evaluación con los valores nuevos (Req 30.3).
        """
        current = self._budgets.get_for_owner(user.id, budget_id)
        if current is None:
            raise NotFoundError(BUDGET_NOT_FOUND_MESSAGE)
        category = self._categories.get_by_id(command.category_id)
        if category is None:
            raise DomainError(CATEGORY_NOT_FOUND_MESSAGE)
        if category.id != current.category_id:
            ensure_assignable_category(category)
        limit = Money.positive(command.limit)
        period = Period.create(command.month, command.year)
        working = replace(current)
        working.update(category=category, limit=limit, period=period)
        found = self._budgets.find_slot(
            working.owner_id, working.category_id, working.period
        )
        if find_duplicate(working, [found] if found is not None else []) is not None:
            raise ConflictError(DUPLICATE_BUDGET_MESSAGE)
        updated = self._budgets.update(working)
        self._uow.commit()
        return BudgetView(budget=updated, evaluation=self._evaluator.evaluate(updated))
