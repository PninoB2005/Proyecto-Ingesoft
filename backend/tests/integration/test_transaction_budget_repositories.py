"""Pruebas de integración de los Repositorios de Transacciones y Presupuestos.

Usan el fixture ``db_session``. Cubren el round trip del Monto en los extremos
(Req 10.7, 42.6), la Fecha_de_Transacción como ``date`` (Req 12.5), el orden
descendente por fecha e Identificador (Req 26.5), los filtros inclusivos
combinados (Req 27.6), ``get_for_owner`` con otro Propietario (D9), el conflicto
de Presupuesto duplicado (Req 15.6) y el orden de ``list_for_owner`` de
Presupuestos (Req 29.7).
"""

from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy.orm import Session

from app.application.exceptions import ConflictError
from app.domain.entities.budget import Budget
from app.domain.entities.category import Category
from app.domain.entities.transaction import Transaction
from app.domain.entities.user import User
from app.domain.repositories.transaction_repository import TransactionFilters
from app.domain.value_objects.email import Email
from app.domain.value_objects.enums import MovementType
from app.domain.value_objects.money import Money
from app.domain.value_objects.period import Period
from app.infrastructure.repositories.sqlalchemy_budget_repository import (
    SqlAlchemyBudgetRepository,
)
from app.infrastructure.repositories.sqlalchemy_category_repository import (
    SqlAlchemyCategoryRepository,
)
from app.infrastructure.repositories.sqlalchemy_transaction_repository import (
    SqlAlchemyTransactionRepository,
)
from app.infrastructure.repositories.sqlalchemy_user_repository import (
    SqlAlchemyUserRepository,
)


@pytest.fixture
def owner(db_session: Session) -> User:
    user = SqlAlchemyUserRepository(db_session).add(
        User.create(name="Ana", email=Email.create("ana@example.com"), password_hash="h")
    )
    db_session.commit()
    return user


@pytest.fixture
def expense_category(db_session: Session) -> Category:
    category = SqlAlchemyCategoryRepository(db_session).add(
        Category.create(name="Comida", type="GASTO", description=None)
    )
    db_session.commit()
    return category


def _tx(owner_id, category, amount, day, type_="GASTO", description=None):
    return Transaction.create(
        owner_id=owner_id,
        category=category,
        type=type_,
        amount=Money.positive(amount),
        transaction_date=day,
        description=description,
    )


def test_amount_boundaries_roundtrip_as_decimal(
    db_session: Session, owner: User, expense_category: Category
) -> None:
    # Arrange
    txs = SqlAlchemyTransactionRepository(db_session)
    low = txs.add(_tx(owner.id, expense_category, "0.01", date(2025, 1, 1)))
    high = txs.add(_tx(owner.id, expense_category, "999999999999.99", date(2025, 1, 2)))
    db_session.commit()

    # Act
    reloaded_low = txs.get_for_owner(owner.id, low.id)
    reloaded_high = txs.get_for_owner(owner.id, high.id)

    # Assert
    assert reloaded_low.amount.amount == Decimal("0.01")
    assert reloaded_high.amount.amount == Decimal("999999999999.99")


def test_transaction_date_roundtrips_as_date(
    db_session: Session, owner: User, expense_category: Category
) -> None:
    # Arrange
    txs = SqlAlchemyTransactionRepository(db_session)
    created = txs.add(_tx(owner.id, expense_category, "5.00", date(2100, 12, 31)))
    db_session.commit()

    # Act
    reloaded = txs.get_for_owner(owner.id, created.id)

    # Assert
    assert reloaded.transaction_date == date(2100, 12, 31)
    assert type(reloaded.transaction_date) is date


def test_list_is_ordered_by_date_then_id_descending(
    db_session: Session, owner: User, expense_category: Category
) -> None:
    # Arrange
    txs = SqlAlchemyTransactionRepository(db_session)
    a = txs.add(_tx(owner.id, expense_category, "1.00", date(2025, 1, 10)))
    b = txs.add(_tx(owner.id, expense_category, "2.00", date(2025, 1, 10)))
    c = txs.add(_tx(owner.id, expense_category, "3.00", date(2025, 1, 5)))
    db_session.commit()

    # Act
    ids = [t.id for t in txs.list_for_owner(owner.id, TransactionFilters())]

    # Assert
    assert ids == [b.id, a.id, c.id]


def test_combined_inclusive_filters(
    db_session: Session, owner: User
) -> None:
    # Arrange
    categories = SqlAlchemyCategoryRepository(db_session)
    txs = SqlAlchemyTransactionRepository(db_session)
    gasto = categories.add(Category.create(name="Comida", type="GASTO", description=None))
    ingreso = categories.add(Category.create(name="Salario", type="INGRESO", description=None))
    db_session.commit()
    inside = txs.add(_tx(owner.id, gasto, "5.00", date(2025, 6, 15)))
    txs.add(_tx(owner.id, gasto, "5.00", date(2025, 7, 1)))  # fuera por fecha
    txs.add(_tx(owner.id, ingreso, "5.00", date(2025, 6, 15), type_="INGRESO"))  # fuera por tipo
    db_session.commit()

    # Act
    result = txs.list_for_owner(
        owner.id,
        TransactionFilters(
            type=MovementType.GASTO,
            category_id=gasto.id,
            start_date=date(2025, 6, 1),
            end_date=date(2025, 6, 30),
        ),
    )

    # Assert
    assert [t.id for t in result] == [inside.id]


def test_get_for_owner_with_other_owner_returns_none(
    db_session: Session, owner: User, expense_category: Category
) -> None:
    # Arrange
    txs = SqlAlchemyTransactionRepository(db_session)
    created = txs.add(_tx(owner.id, expense_category, "5.00", date(2025, 1, 1)))
    db_session.commit()

    # Act
    result = txs.get_for_owner(owner.id + 999, created.id)

    # Assert
    assert result is None


def test_duplicate_budget_raises_conflict(
    db_session: Session, owner: User, expense_category: Category
) -> None:
    # Arrange
    budgets = SqlAlchemyBudgetRepository(db_session)
    budgets.add(
        Budget.create(
            owner_id=owner.id, category=expense_category,
            limit=Money.positive("100.00"), period=Period.create(6, 2025),
        )
    )
    db_session.commit()

    # Act / Assert
    with pytest.raises(ConflictError):
        budgets.add(
            Budget.create(
                owner_id=owner.id, category=expense_category,
                limit=Money.positive("200.00"), period=Period.create(6, 2025),
            )
        )
        db_session.flush()


def test_budget_list_order(
    db_session: Session, owner: User, expense_category: Category
) -> None:
    # Arrange
    budgets = SqlAlchemyBudgetRepository(db_session)
    b_2025_01 = budgets.add(Budget.create(owner_id=owner.id, category=expense_category,
        limit=Money.positive("10.00"), period=Period.create(1, 2025)))
    b_2025_06 = budgets.add(Budget.create(owner_id=owner.id, category=expense_category,
        limit=Money.positive("10.00"), period=Period.create(6, 2025)))
    b_2024_12 = budgets.add(Budget.create(owner_id=owner.id, category=expense_category,
        limit=Money.positive("10.00"), period=Period.create(12, 2024)))
    db_session.commit()

    # Act
    ids = [b.id for b in budgets.list_for_owner(owner.id)]

    # Assert
    # Año descendente, mes descendente: 2025-06, 2025-01, 2024-12.
    assert ids == [b_2025_06.id, b_2025_01.id, b_2024_12.id]
