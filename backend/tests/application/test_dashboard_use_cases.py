"""Pruebas de los Casos_de_Uso del Dashboard con dobles (Req 32 a 35, 46.1).

Usan los Repositorios en memoria de ``tests.memory_repositories`` y
``FixedClock``, de modo que el Período por defecto, las
Transacciones_Futuras (posteriores a ``clock.today()``) y el aislamiento por
Usuario se verifican sin Base_de_Datos y de forma determinista.
"""

from datetime import date
from decimal import Decimal

from app.application.services.budget_evaluation_service import BudgetEvaluationService
from app.application.use_cases.dashboard.get_budget_status import GetBudgetStatus
from app.application.use_cases.dashboard.get_expenses_by_category import (
    GetExpensesByCategory,
)
from app.application.use_cases.dashboard.get_monthly_summary import GetMonthlySummary
from app.application.use_cases.dashboard.get_summary import GetSummary
from app.domain.entities.budget import Budget
from app.domain.entities.category import Category
from app.domain.entities.transaction import Transaction
from app.domain.entities.user import User
from app.domain.value_objects.email import Email
from app.domain.value_objects.enums import MovementType, Role
from app.domain.value_objects.money import Money
from app.domain.value_objects.period import Period
from tests.fakes import FixedClock
from tests.memory_repositories import InMemoryRepositories, create_repositories

_TODAY = date(2024, 3, 10)
_ZERO = Decimal("0.00")


def _repos() -> tuple[InMemoryRepositories, FixedClock]:
    clock = FixedClock(_TODAY)
    return create_repositories(clock), clock


def _add_user(repos: InMemoryRepositories, email: str) -> User:
    return repos.users.add(
        User(
            id=None,
            name="Usuario",
            email=Email(email),
            password_hash="hash-no-real",
            role=Role.USER,
            is_active=True,
            created_at=None,
        )
    )


def _add_category(
    repos: InMemoryRepositories, name: str, type_: MovementType = MovementType.GASTO
) -> Category:
    return repos.categories.add(Category.create(name=name, type=type_, description=None))


def _deactivate(repos: InMemoryRepositories, category: Category) -> Category:
    category.update(
        name=category.name.value,
        type=category.type,
        description=category.description,
        is_active=False,
    )
    return repos.categories.update(category)


def _add_tx(
    repos: InMemoryRepositories,
    owner: User,
    category: Category,
    amount: str,
    on: date,
) -> Transaction:
    return repos.transactions.add(
        Transaction.create(
            owner_id=owner.id,
            category=category,
            type=category.type,
            amount=Money(Decimal(amount)),
            transaction_date=on,
            description=None,
        )
    )


def _add_budget(
    repos: InMemoryRepositories,
    owner: User,
    category: Category,
    limit: str,
    period: Period,
) -> Budget:
    return repos.budgets.add(
        Budget.create(
            owner_id=owner.id,
            category=category,
            limit=Money(Decimal(limit)),
            period=period,
        )
    )


# --- GetSummary ---------------------------------------------------------------


def test_summary_without_month_and_year_uses_clock_period() -> None:
    # Arrange
    repos, clock = _repos()
    user = _add_user(repos, "ana@example.com")
    salary = _add_category(repos, "Salario", MovementType.INGRESO)
    food = _add_category(repos, "Comida")
    _add_tx(repos, user, salary, "1000.00", date(2024, 3, 1))
    _add_tx(repos, user, food, "250.50", date(2024, 3, 5))
    _add_tx(repos, user, food, "99.99", date(2024, 2, 29))

    # Act
    summary = GetSummary(repos.transactions, clock).execute(user)

    # Assert
    assert (summary.month, summary.year) == (3, 2024)
    assert summary.income == Decimal("1000.00")
    assert summary.expense == Decimal("250.50")
    assert summary.balance == Decimal("749.50")


def test_summary_with_only_year_uses_clock_month() -> None:
    # Arrange
    repos, clock = _repos()
    user = _add_user(repos, "ana@example.com")
    food = _add_category(repos, "Comida")
    _add_tx(repos, user, food, "40.00", date(2023, 3, 15))
    _add_tx(repos, user, food, "70.00", date(2024, 3, 15))

    # Act
    summary = GetSummary(repos.transactions, clock).execute(user, year=2023)

    # Assert
    assert (summary.month, summary.year) == (3, 2023)
    assert summary.expense == Decimal("40.00")
    assert summary.balance == Decimal("-40.00")


def test_summary_with_only_month_uses_clock_year() -> None:
    # Arrange
    repos, clock = _repos()
    user = _add_user(repos, "ana@example.com")
    food = _add_category(repos, "Comida")
    _add_tx(repos, user, food, "15.25", date(2024, 7, 1))
    _add_tx(repos, user, food, "80.00", date(2023, 7, 1))

    # Act
    summary = GetSummary(repos.transactions, clock).execute(user, month=7)

    # Assert
    assert (summary.month, summary.year) == (7, 2024)
    assert summary.expense == Decimal("15.25")


def test_summary_without_transactions_reports_zeros() -> None:
    # Arrange
    repos, clock = _repos()
    user = _add_user(repos, "ana@example.com")

    # Act
    summary = GetSummary(repos.transactions, clock).execute(user, month=5, year=2024)

    # Assert
    assert (summary.month, summary.year) == (5, 2024)
    assert (summary.income, summary.expense, summary.balance) == (_ZERO, _ZERO, _ZERO)


def test_summary_includes_future_transaction_of_period() -> None:
    # Arrange
    repos, clock = _repos()
    user = _add_user(repos, "ana@example.com")
    food = _add_category(repos, "Comida")
    _add_tx(repos, user, food, "10.00", date(2024, 3, 1))
    _add_tx(repos, user, food, "35.00", date(2024, 3, 31))

    # Act
    summary = GetSummary(repos.transactions, clock).execute(user)

    # Assert
    assert date(2024, 3, 31) > clock.today()
    assert summary.expense == Decimal("45.00")
    assert summary.balance == Decimal("-45.00")


def test_summary_excludes_transactions_of_other_user() -> None:
    # Arrange
    repos, clock = _repos()
    user = _add_user(repos, "ana@example.com")
    other = _add_user(repos, "luis@example.com")
    salary = _add_category(repos, "Salario", MovementType.INGRESO)
    food = _add_category(repos, "Comida")
    _add_tx(repos, user, food, "20.00", date(2024, 3, 2))
    _add_tx(repos, other, salary, "5000.00", date(2024, 3, 2))
    _add_tx(repos, other, food, "300.00", date(2024, 3, 3))

    # Act
    summary = GetSummary(repos.transactions, clock).execute(user)

    # Assert
    assert summary.income == _ZERO
    assert summary.expense == Decimal("20.00")
    assert summary.balance == Decimal("-20.00")


# --- GetExpensesByCategory ----------------------------------------------------


def test_expenses_by_category_orders_by_total_then_id_and_includes_inactive() -> None:
    # Arrange
    repos, clock = _repos()
    user = _add_user(repos, "ana@example.com")
    salary = _add_category(repos, "Salario", MovementType.INGRESO)
    food = _add_category(repos, "Comida")
    transport = _add_category(repos, "Transporte")
    leisure = _add_category(repos, "Ocio")
    _add_tx(repos, user, salary, "900.00", date(2024, 3, 1))
    _add_tx(repos, user, leisure, "100.00", date(2024, 3, 2))
    _add_tx(repos, user, transport, "60.00", date(2024, 3, 3))
    _add_tx(repos, user, transport, "40.00", date(2024, 3, 4))
    _add_tx(repos, user, food, "50.00", date(2024, 3, 5))
    _deactivate(repos, leisure)

    # Act
    views = GetExpensesByCategory(repos.transactions, repos.categories, clock).execute(
        user
    )

    # Assert
    assert [(v.category_id, v.name, v.total, v.percentage) for v in views] == [
        (transport.id, "Transporte", Decimal("100.00"), Decimal("40.00")),
        (leisure.id, "Ocio", Decimal("100.00"), Decimal("40.00")),
        (food.id, "Comida", Decimal("50.00"), Decimal("20.00")),
    ]
    assert transport.id < leisure.id
    assert repos.categories.get_by_id(leisure.id).is_active is False


def test_expenses_by_category_uses_clock_period_includes_future_and_excludes_other_user() -> None:
    # Arrange
    repos, clock = _repos()
    user = _add_user(repos, "ana@example.com")
    other = _add_user(repos, "luis@example.com")
    food = _add_category(repos, "Comida")
    transport = _add_category(repos, "Transporte")
    _add_tx(repos, user, food, "30.00", date(2024, 3, 9))
    _add_tx(repos, user, food, "45.00", date(2024, 3, 25))
    _add_tx(repos, user, transport, "500.00", date(2024, 4, 1))
    _add_tx(repos, other, transport, "999.00", date(2024, 3, 9))

    # Act
    views = GetExpensesByCategory(repos.transactions, repos.categories, clock).execute(
        user
    )

    # Assert
    assert date(2024, 3, 25) > clock.today()
    assert [(v.category_id, v.total, v.percentage) for v in views] == [
        (food.id, Decimal("75.00"), Decimal("100.00")),
    ]


# --- GetMonthlySummary --------------------------------------------------------


def test_monthly_summary_returns_twelve_months_with_zeros_in_empty_months() -> None:
    # Arrange
    repos, clock = _repos()
    user = _add_user(repos, "ana@example.com")
    other = _add_user(repos, "luis@example.com")
    salary = _add_category(repos, "Salario", MovementType.INGRESO)
    food = _add_category(repos, "Comida")
    _add_tx(repos, user, salary, "1200.00", date(2024, 1, 31))
    _add_tx(repos, user, food, "200.00", date(2024, 1, 15))
    _add_tx(repos, user, food, "75.50", date(2024, 3, 10))
    _add_tx(repos, user, food, "300.00", date(2024, 11, 20))
    _add_tx(repos, user, food, "1.00", date(2023, 12, 31))
    _add_tx(repos, other, salary, "800.00", date(2024, 2, 1))

    # Act
    months = GetMonthlySummary(repos.transactions, clock).execute(user)

    # Assert
    assert [m.month for m in months] == list(range(1, 13))
    by_month = {m.month: (m.income, m.expense, m.balance) for m in months}
    assert by_month[1] == (Decimal("1200.00"), Decimal("200.00"), Decimal("1000.00"))
    assert by_month[3] == (_ZERO, Decimal("75.50"), Decimal("-75.50"))
    assert by_month[11] == (_ZERO, Decimal("300.00"), Decimal("-300.00"))
    for month in (2, 4, 5, 6, 7, 8, 9, 10, 12):
        assert by_month[month] == (_ZERO, _ZERO, _ZERO)


def test_monthly_summary_with_explicit_year_ignores_clock_year() -> None:
    # Arrange
    repos, clock = _repos()
    user = _add_user(repos, "ana@example.com")
    food = _add_category(repos, "Comida")
    _add_tx(repos, user, food, "12.34", date(2023, 6, 1))
    _add_tx(repos, user, food, "50.00", date(2024, 6, 1))

    # Act
    months = GetMonthlySummary(repos.transactions, clock).execute(user, year=2023)

    # Assert
    assert len(months) == 12
    assert months[5].month == 6
    assert months[5].expense == Decimal("12.34")
    assert sum((m.expense for m in months), _ZERO) == Decimal("12.34")


def test_monthly_summary_includes_future_transaction_of_year() -> None:
    # Arrange
    repos, clock = _repos()
    user = _add_user(repos, "ana@example.com")
    food = _add_category(repos, "Comida")
    _add_tx(repos, user, food, "88.00", date(2024, 12, 31))

    # Act
    months = GetMonthlySummary(repos.transactions, clock).execute(user)

    # Assert
    assert date(2024, 12, 31) > clock.today()
    assert months[11].expense == Decimal("88.00")
    assert months[11].balance == Decimal("-88.00")


# --- GetBudgetStatus ----------------------------------------------------------


def test_budget_status_orders_by_id_and_matches_evaluation_service() -> None:
    # Arrange
    repos, clock = _repos()
    user = _add_user(repos, "ana@example.com")
    other = _add_user(repos, "luis@example.com")
    food = _add_category(repos, "Comida")
    transport = _add_category(repos, "Transporte")
    leisure = _add_category(repos, "Ocio")
    march = Period.create(3, 2024)
    leisure_budget = _add_budget(repos, user, leisure, "100.00", march)
    food_budget = _add_budget(repos, user, food, "200.00", march)
    transport_budget = _add_budget(repos, user, transport, "50.00", march)
    _add_budget(repos, user, food, "999.00", Period.create(4, 2024))
    _add_budget(repos, other, food, "10.00", march)
    _add_tx(repos, user, food, "150.00", date(2024, 3, 2))
    _add_tx(repos, user, food, "20.00", date(2024, 3, 28))
    _add_tx(repos, user, transport, "60.00", date(2024, 3, 5))
    _add_tx(repos, other, leisure, "500.00", date(2024, 3, 5))
    _deactivate(repos, leisure)
    evaluator = BudgetEvaluationService(repos.transactions)

    # Act
    views = GetBudgetStatus(repos.budgets, repos.categories, evaluator, clock).execute(
        user
    )

    # Assert
    assert [v.budget.id for v in views] == [
        leisure_budget.id,
        food_budget.id,
        transport_budget.id,
    ]
    assert [v.budget.id for v in views] == sorted(v.budget.id for v in views)
    assert [v.category_name for v in views] == ["Ocio", "Comida", "Transporte"]
    for view in views:
        assert view.evaluation == evaluator.evaluate(view.budget)
    assert [v.evaluation.spent for v in views] == [
        _ZERO,
        Decimal("170.00"),
        Decimal("60.00"),
    ]
