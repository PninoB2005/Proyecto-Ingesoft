"""Caso_de_Uso CreateBudget: creación de un Presupuesto (Req 14, 15, 29).

Valida la Categoría (existe, activa y de tipo ``GASTO``), el Límite y el
Período; rechaza el duplicado de Propietario, Categoría y Período con
``ConflictError`` sin persistir nada (Req 15.2, 15.4); si no hay duplicado,
persiste, confirma y devuelve el Presupuesto con su evaluación (Req 29.2,
29.6).

Este módulo solo importa la biblioteca estándar, ``app.domain`` y
``app.application`` (Req 39.3).
"""

from app.application.dto import BudgetCommand, BudgetView
from app.application.exceptions import ConflictError
from app.application.ports import UnitOfWork
from app.application.services.budget_evaluation_service import BudgetEvaluationService
from app.domain.entities.budget import Budget
from app.domain.entities.user import User
from app.domain.exceptions.errors import DomainError
from app.domain.repositories.budget_repository import BudgetRepository
from app.domain.repositories.category_repository import CategoryRepository
from app.domain.services.budget_uniqueness import find_duplicate
from app.domain.services.category_assignment import ensure_assignable_category
from app.domain.value_objects.money import Money
from app.domain.value_objects.period import Period

CATEGORY_NOT_FOUND_MESSAGE = "La categoría indicada para el presupuesto no existe."
DUPLICATE_BUDGET_MESSAGE = (
    "Ya existe un presupuesto para esa categoría en ese período."
)


class CreateBudget:
    """Crea un Presupuesto del Usuario_Autenticado (Req 29.2)."""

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

    def execute(self, user: User, command: BudgetCommand) -> BudgetView:
        """Crea el Presupuesto de ``command`` con ``user`` como Propietario.

        Pasos y excepciones, en este orden:

        1. Categoría por Identificador; ``DomainError`` si no existe (Req 14.5).
        2. ``ensure_assignable_category``: ``InactiveCategoryError`` (Req 14.7).
        3. ``Money.positive``: ``MoneyError`` si el Límite no es válido (Req 14.2).
        4. ``Period.create``: ``PeriodError`` (Req 14.4).
        5. ``Budget.create``: ``CategoryTypeMismatchError`` para ``INGRESO``
           (Req 14.6). El Propietario es siempre ``user`` (Req 13.3).
        6. ``find_slot`` y ``find_duplicate``: ``ConflictError`` sin ``add`` ni
           ``commit`` (Req 15.2, 15.4).
        7. ``add``, ``commit`` y evaluación del Presupuesto creado (Req 29.6).
        """
        category = self._categories.get_by_id(command.category_id)
        if category is None:
            raise DomainError(CATEGORY_NOT_FOUND_MESSAGE)
        ensure_assignable_category(category)
        limit = Money.positive(command.limit)
        period = Period.create(command.month, command.year)
        candidate = Budget.create(
            owner_id=user.id, category=category, limit=limit, period=period
        )
        found = self._budgets.find_slot(
            candidate.owner_id, candidate.category_id, candidate.period
        )
        if find_duplicate(candidate, [found] if found is not None else []) is not None:
            raise ConflictError(DUPLICATE_BUDGET_MESSAGE)
        created = self._budgets.add(candidate)
        self._uow.commit()
        return BudgetView(budget=created, evaluation=self._evaluator.evaluate(created))
