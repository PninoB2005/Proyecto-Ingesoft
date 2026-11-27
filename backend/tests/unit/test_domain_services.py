"""Pruebas unitarias de los servicios de dominio (tarea 4.8).

Verifican con casos concretos ``compute_balance`` y ``compute_totals``
(Req 17.2, 17.3), ``accumulate_spent`` (Req 12.4, 16.1) y ``evaluate_budget``
(Req 16.2, 16.5 a 16.7).

Cada prueba sigue las secciones Arrange, Act y Assert (Req 45.4), tiene un
nombre que indica la regla y el resultado esperado (Req 45.5) y afirma un
valor o un estado concreto (Req 45.6). No usan Base_de_Datos, servidor HTTP
ni red (Req 45.3).
"""

from datetime import date, timedelta
from decimal import Decimal

from app.domain.entities.budget import Budget
from app.domain.entities.transaction import Transaction
from app.domain.services.balance import compute_balance, compute_totals
from app.domain.services.budget_evaluation import accumulate_spent, evaluate_budget
from app.domain.value_objects.enums import BudgetStatus, MovementType
from app.domain.value_objects.money import Money
from app.domain.value_objects.period import Period

OWNER_ID = 1
OTHER_OWNER_ID = 2
EXPENSE_CATEGORY_ID = 10
OTHER_EXPENSE_CATEGORY_ID = 11
INCOME_CATEGORY_ID = 20


def _transaction(
    movement_type: MovementType,
    amount: str,
    *,
    transaction_date: date = date(2025, 3, 15),
    owner_id: int = OWNER_ID,
    category_id: int | None = None,
) -> Transaction:
    """Devuelve una Transacción persistida con los datos indicados."""
    if category_id is None:
        category_id = (
            INCOME_CATEGORY_ID
            if movement_type == MovementType.INGRESO
            else EXPENSE_CATEGORY_ID
        )
    return Transaction(
        id=None,
        owner_id=owner_id,
        category_id=category_id,
        type=movement_type,
        amount=Money.positive(amount),
        transaction_date=transaction_date,
        description=None,
        created_at=None,
    )


def _budget(period: Period, limit: str = "500.00") -> Budget:
    """Devuelve un Presupuesto del Propietario y la Categoría de gasto base."""
    return Budget(
        id=1,
        owner_id=OWNER_ID,
        category_id=EXPENSE_CATEGORY_ID,
        limit=Money.positive(limit),
        period=period,
        created_at=None,
    )


def test_compute_balance_of_empty_set_returns_zero() -> None:
    # Arrange
    transactions: list[Transaction] = []

    # Act
    balance = compute_balance(transactions)

    # Assert
    assert balance == Decimal("0.00")
    assert str(balance) == "0.00"


def test_compute_balance_with_more_expense_than_income_returns_exact_negative() -> None:
    # Arrange
    transactions = [
        _transaction(MovementType.INGRESO, "100.10"),
        _transaction(MovementType.GASTO, "200.25"),
    ]

    # Act
    balance = compute_balance(transactions)

    # Assert
    assert balance == Decimal("-100.15")
    assert str(balance) == "-100.15"


def test_compute_totals_returns_income_expense_and_balance() -> None:
    # Arrange
    transactions = [
        _transaction(MovementType.INGRESO, "1500.00"),
        _transaction(MovementType.INGRESO, "250.50"),
        _transaction(MovementType.GASTO, "300.25"),
        _transaction(MovementType.GASTO, "49.75"),
    ]

    # Act
    totals = compute_totals(transactions)

    # Assert
    assert totals == (Decimal("1750.50"), Decimal("350.00"), Decimal("1400.50"))
    assert [str(value) for value in totals] == ["1750.50", "350.00", "1400.50"]


def test_accumulate_spent_sums_only_matching_expenses_including_future_one() -> None:
    # Arrange
    future_period = Period.from_date(date.today() + timedelta(days=40))
    inside = future_period.first_day()
    future_day = future_period.last_day()
    other_period_day = future_period.first_day() - timedelta(days=1)
    budget = _budget(future_period)
    transactions = [
        _transaction(MovementType.GASTO, "120.40", transaction_date=inside),
        _transaction(MovementType.GASTO, "79.60", transaction_date=future_day),
        _transaction(MovementType.INGRESO, "900.00", transaction_date=inside),
        _transaction(
            MovementType.GASTO,
            "55.00",
            transaction_date=inside,
            category_id=OTHER_EXPENSE_CATEGORY_ID,
        ),
        _transaction(
            MovementType.GASTO,
            "66.00",
            transaction_date=inside,
            owner_id=OTHER_OWNER_ID,
        ),
        _transaction(MovementType.GASTO, "77.00", transaction_date=other_period_day),
    ]

    # Act
    spent = accumulate_spent(budget, transactions)

    # Assert
    assert future_day > date.today()
    assert spent == Decimal("200.00")
    assert str(spent) == "200.00"


def test_evaluate_budget_without_expenses_returns_zero_percentage_and_ok() -> None:
    # Arrange
    limit = Money.positive("500.00")
    spent = Decimal("0.00")

    # Act
    evaluation = evaluate_budget(limit, spent)

    # Assert
    assert evaluation.spent == Decimal("0.00")
    assert evaluation.percentage == Decimal("0.00")
    assert str(evaluation.percentage) == "0.00"
    assert evaluation.status == BudgetStatus.OK


def test_evaluate_budget_at_exactly_eighty_percent_returns_warning() -> None:
    # Arrange
    limit = Money.positive("500.00")
    spent = Decimal("400.00")

    # Act
    evaluation = evaluate_budget(limit, spent)

    # Assert
    assert evaluation.spent == Decimal("400.00")
    assert evaluation.percentage == Decimal("80.00")
    assert evaluation.status == BudgetStatus.WARNING


def test_evaluate_budget_one_cent_over_limit_returns_exceeded() -> None:
    # Arrange
    limit = Money.positive("500.00")
    spent = Decimal("500.01")

    # Act
    evaluation = evaluate_budget(limit, spent)

    # Assert
    assert evaluation.spent == Decimal("500.01")
    assert evaluation.percentage == Decimal("100.00")
    assert evaluation.status == BudgetStatus.EXCEEDED
