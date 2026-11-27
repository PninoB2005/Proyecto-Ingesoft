"""Pruebas de los Casos_de_Uso de Presupuestos con dobles (Req 46.1, 46.4, 46.5).

Los Repositorios y la Unidad_de_Trabajo se sustituyen por dobles
``create_autospec`` de sus ``Protocol``. La evaluación usa un
``BudgetEvaluationService`` real sobre un Repositorio de Transacciones doble,
de modo que cada prueba verifica el número de llamadas, los argumentos y la
evaluación calculada sin Base_de_Datos.
"""

from datetime import date, datetime, timezone
from decimal import Decimal
from unittest.mock import create_autospec

import pytest

from app.application.dto import BudgetCommand
from app.application.exceptions import ConflictError
from app.application.ports import UnitOfWork
from app.application.services.budget_evaluation_service import BudgetEvaluationService
from app.application.use_cases.budgets.create_budget import CreateBudget
from app.application.use_cases.budgets.update_budget import UpdateBudget
from app.domain.entities.budget import Budget
from app.domain.entities.category import Category
from app.domain.entities.transaction import Transaction
from app.domain.entities.user import User
from app.domain.exceptions.errors import CategoryTypeMismatchError
from app.domain.repositories.budget_repository import BudgetRepository
from app.domain.repositories.category_repository import CategoryRepository
from app.domain.repositories.transaction_repository import (
    TransactionFilters,
    TransactionRepository,
)
from app.domain.value_objects.category_name import CategoryName
from app.domain.value_objects.email import Email
from app.domain.value_objects.enums import BudgetStatus, MovementType, Role
from app.domain.value_objects.money import Money
from app.domain.value_objects.period import Period

_CREATED_AT = datetime(2024, 1, 1, 12, 0, tzinfo=timezone.utc)
_USER_ID = 7
_CATEGORY_ID = 3


def _user(user_id: int = _USER_ID) -> User:
    return User(
        id=user_id,
        name="Ana",
        email=Email(f"ana{user_id}@example.com"),
        password_hash="hash-no-real",
        role=Role.USER,
        is_active=True,
        created_at=_CREATED_AT,
    )


def _category(
    category_id: int = _CATEGORY_ID,
    type_: MovementType = MovementType.GASTO,
) -> Category:
    return Category(
        id=category_id,
        name=CategoryName(f"Categoria {category_id}"),
        type=type_,
        description=None,
        is_active=True,
    )


def _budget(
    budget_id: int | None = 11,
    category_id: int = _CATEGORY_ID,
    limit: str = "500.00",
    month: int = 5,
    year: int = 2024,
) -> Budget:
    return Budget(
        id=budget_id,
        owner_id=_USER_ID,
        category_id=category_id,
        limit=Money(Decimal(limit)),
        period=Period.create(month, year),
        created_at=_CREATED_AT if budget_id is not None else None,
    )


def _expense(tx_id: int, amount: str, day: int, month: int = 5) -> Transaction:
    return Transaction(
        id=tx_id,
        owner_id=_USER_ID,
        category_id=_CATEGORY_ID,
        type=MovementType.GASTO,
        amount=Money(Decimal(amount)),
        transaction_date=date(2024, month, day),
        description=None,
        created_at=_CREATED_AT,
    )


def _command(
    category_id: int = _CATEGORY_ID,
    limit: str = "500.00",
    month: int = 5,
    year: int = 2024,
) -> BudgetCommand:
    return BudgetCommand(
        category_id=category_id, limit=Decimal(limit), month=month, year=year
    )


def _filters(month: int = 5, year: int = 2024) -> TransactionFilters:
    period = Period.create(month, year)
    return TransactionFilters(
        type=MovementType.GASTO,
        category_id=_CATEGORY_ID,
        start_date=period.first_day(),
        end_date=period.last_day(),
    )


def _doubles():
    budgets = create_autospec(BudgetRepository, instance=True)
    categories = create_autospec(CategoryRepository, instance=True)
    transactions = create_autospec(TransactionRepository, instance=True)
    uow = create_autospec(UnitOfWork, instance=True)
    evaluator = BudgetEvaluationService(transactions)
    return budgets, categories, transactions, evaluator, uow


# --- CreateBudget ---


def test_create_budget_duplicate_slot_raises_conflict_without_add_or_commit():
    # Arrange
    budgets, categories, transactions, evaluator, uow = _doubles()
    categories.get_by_id.return_value = _category()
    budgets.find_slot.return_value = _budget(budget_id=11)
    use_case = CreateBudget(budgets, categories, evaluator, uow)

    # Act
    with pytest.raises(ConflictError):
        use_case.execute(_user(), _command(limit="300.00"))

    # Assert
    categories.get_by_id.assert_called_once_with(_CATEGORY_ID)
    budgets.find_slot.assert_called_once_with(
        _USER_ID, _CATEGORY_ID, Period.create(5, 2024)
    )
    budgets.add.assert_not_called()
    uow.commit.assert_not_called()
    transactions.list_for_owner.assert_not_called()


def test_create_budget_valid_adds_once_commits_and_evaluates_with_transactions():
    # Arrange
    budgets, categories, transactions, evaluator, uow = _doubles()
    categories.get_by_id.return_value = _category()
    budgets.find_slot.return_value = None
    persisted = _budget(budget_id=11)
    budgets.add.return_value = persisted
    transactions.list_for_owner.return_value = [
        _expense(1, "200.00", day=2),
        _expense(2, "210.50", day=31),
    ]
    use_case = CreateBudget(budgets, categories, evaluator, uow)

    # Act
    view = use_case.execute(_user(), _command())

    # Assert
    budgets.find_slot.assert_called_once_with(
        _USER_ID, _CATEGORY_ID, Period.create(5, 2024)
    )
    budgets.add.assert_called_once_with(_budget(budget_id=None))
    uow.commit.assert_called_once_with()
    transactions.list_for_owner.assert_called_once_with(_USER_ID, _filters())
    assert view.budget is persisted
    assert view.evaluation.spent == Decimal("410.50")
    assert view.evaluation.percentage == Decimal("82.10")
    assert view.evaluation.status is BudgetStatus.WARNING


def test_create_budget_with_income_category_raises_type_mismatch_without_add():
    # Arrange
    budgets, categories, transactions, evaluator, uow = _doubles()
    categories.get_by_id.return_value = _category(type_=MovementType.INGRESO)
    use_case = CreateBudget(budgets, categories, evaluator, uow)

    # Act
    with pytest.raises(CategoryTypeMismatchError):
        use_case.execute(_user(), _command())

    # Assert
    categories.get_by_id.assert_called_once_with(_CATEGORY_ID)
    budgets.find_slot.assert_not_called()
    budgets.add.assert_not_called()
    uow.commit.assert_not_called()
    transactions.list_for_owner.assert_not_called()


# --- UpdateBudget ---


def test_update_budget_keeping_its_own_slot_is_accepted():
    # Arrange
    budgets, categories, transactions, evaluator, uow = _doubles()
    budgets.get_for_owner.return_value = _budget(budget_id=11)
    categories.get_by_id.return_value = _category()
    budgets.find_slot.return_value = _budget(budget_id=11)
    budgets.update.side_effect = lambda budget: budget
    transactions.list_for_owner.return_value = []
    use_case = UpdateBudget(budgets, categories, evaluator, uow)

    # Act
    view = use_case.execute(_user(), 11, _command(limit="600.00"))

    # Assert
    budgets.get_for_owner.assert_called_once_with(_USER_ID, 11)
    categories.get_by_id.assert_called_once_with(_CATEGORY_ID)
    budgets.find_slot.assert_called_once_with(
        _USER_ID, _CATEGORY_ID, Period.create(5, 2024)
    )
    budgets.update.assert_called_once_with(_budget(budget_id=11, limit="600.00"))
    uow.commit.assert_called_once_with()
    transactions.list_for_owner.assert_called_once_with(_USER_ID, _filters())
    assert view.budget == _budget(budget_id=11, limit="600.00")
    assert view.evaluation.spent == Decimal("0.00")
    assert view.evaluation.percentage == Decimal("0.00")
    assert view.evaluation.status is BudgetStatus.OK


def test_update_budget_into_another_budgets_slot_raises_conflict_without_update():
    # Arrange
    budgets, categories, transactions, evaluator, uow = _doubles()
    current = _budget(budget_id=11, month=5)
    budgets.get_for_owner.return_value = current
    categories.get_by_id.return_value = _category()
    budgets.find_slot.return_value = _budget(budget_id=12, month=6)
    use_case = UpdateBudget(budgets, categories, evaluator, uow)

    # Act
    with pytest.raises(ConflictError):
        use_case.execute(_user(), 11, _command(month=6))

    # Assert
    budgets.get_for_owner.assert_called_once_with(_USER_ID, 11)
    budgets.find_slot.assert_called_once_with(
        _USER_ID, _CATEGORY_ID, Period.create(6, 2024)
    )
    budgets.update.assert_not_called()
    uow.commit.assert_not_called()
    transactions.list_for_owner.assert_not_called()
    assert current == _budget(budget_id=11, month=5)


# --- BudgetEvaluationService ---


def test_evaluation_service_passes_gasto_category_and_period_bounds_to_list_for_owner():
    # Arrange
    transactions = create_autospec(TransactionRepository, instance=True)
    transactions.list_for_owner.return_value = [_expense(1, "120.00", 29, month=2)]
    service = BudgetEvaluationService(transactions)
    budget = _budget(budget_id=11, limit="100.00", month=2, year=2024)

    # Act
    evaluation = service.evaluate(budget)

    # Assert
    transactions.list_for_owner.assert_called_once_with(
        _USER_ID,
        TransactionFilters(
            type=MovementType.GASTO,
            category_id=_CATEGORY_ID,
            start_date=date(2024, 2, 1),
            end_date=date(2024, 2, 29),
        ),
    )
    assert evaluation.spent == Decimal("120.00")
    assert evaluation.percentage == Decimal("120.00")
    assert evaluation.status is BudgetStatus.EXCEEDED
