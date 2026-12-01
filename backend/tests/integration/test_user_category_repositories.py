"""Pruebas de integración de los Repositorios de Usuarios y Categorías.

Usan el fixture ``db_session`` (SQLite temporal con el esquema creado). Cubren
el ``PRAGMA foreign_keys`` activo (Req 41.5), ``created_at`` con zona UTC
(Req 42.7), los conflictos de unicidad y de clave foránea (Req 3.3, 7.6, 9.4),
los Identificadores fuera de rango (DT13) y los órdenes de ``list_all``
(Req 31.1, 36.2).
"""

from datetime import date, datetime, timezone

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.application.exceptions import ConflictError
from app.domain.entities.budget import Budget
from app.domain.entities.category import Category
from app.domain.entities.transaction import Transaction
from app.domain.entities.user import User
from app.domain.value_objects.email import Email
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


def _new_user(email: str = "ana@example.com", name: str = "Ana") -> User:
    return User.create(name=name, email=Email.create(email), password_hash="h")


def _new_category(name: str, type_: str = "GASTO") -> Category:
    return Category.create(name=name, type=type_, description=None)


def test_foreign_keys_pragma_is_enabled(db_session: Session) -> None:
    # Arrange
    # Act
    value = db_session.execute(text("PRAGMA foreign_keys")).scalar()

    # Assert
    assert value == 1


def test_user_created_at_returns_with_utc_tzinfo(db_session: Session) -> None:
    # Arrange
    users = SqlAlchemyUserRepository(db_session)

    # Act
    saved = users.add(_new_user())
    db_session.commit()
    reloaded = users.get_by_id(saved.id)

    # Assert
    assert isinstance(reloaded.created_at, datetime)
    assert reloaded.created_at.tzinfo == timezone.utc


def test_duplicate_email_raises_conflict(db_session: Session) -> None:
    # Arrange
    users = SqlAlchemyUserRepository(db_session)
    users.add(_new_user("ana@example.com"))
    db_session.commit()

    # Act / Assert
    with pytest.raises(ConflictError):
        users.add(_new_user("ana@example.com", name="Otra"))
        db_session.flush()


def test_duplicate_normalized_name_raises_conflict(db_session: Session) -> None:
    # Arrange
    categories = SqlAlchemyCategoryRepository(db_session)
    categories.add(_new_category("Comida"))
    db_session.commit()

    # Act / Assert
    with pytest.raises(ConflictError):
        categories.add(_new_category(" comida "))
        db_session.flush()


def test_deleting_referenced_category_raises_conflict(db_session: Session) -> None:
    # Arrange
    users = SqlAlchemyUserRepository(db_session)
    categories = SqlAlchemyCategoryRepository(db_session)
    txs = SqlAlchemyTransactionRepository(db_session)
    owner = users.add(_new_user())
    category = categories.add(_new_category("Comida"))
    txs.add(
        Transaction.create(
            owner_id=owner.id,
            category=category,
            type="GASTO",
            amount=Money.positive("5.00"),
            transaction_date=date(2025, 1, 1),
            description=None,
        )
    )
    db_session.commit()

    # Act / Assert
    assert categories.is_referenced(category.id) is True
    with pytest.raises(ConflictError):
        categories.delete(category)
        db_session.flush()


def test_referenced_by_budget_blocks_delete(db_session: Session) -> None:
    # Arrange
    users = SqlAlchemyUserRepository(db_session)
    categories = SqlAlchemyCategoryRepository(db_session)
    budgets = SqlAlchemyBudgetRepository(db_session)
    owner = users.add(_new_user())
    category = categories.add(_new_category("Comida"))
    budgets.add(
        Budget.create(
            owner_id=owner.id,
            category=category,
            limit=Money.positive("100.00"),
            period=Period.create(1, 2025),
        )
    )
    db_session.commit()

    # Act
    referenced = categories.is_referenced(category.id)

    # Assert
    assert referenced is True


def test_out_of_range_id_returns_none_without_error(db_session: Session) -> None:
    # Arrange
    users = SqlAlchemyUserRepository(db_session)
    categories = SqlAlchemyCategoryRepository(db_session)

    # Act
    user = users.get_by_id(2**63)
    category = categories.get_by_id(2**63)

    # Assert
    assert user is None
    assert category is None


def test_user_list_all_is_ordered_by_id(db_session: Session) -> None:
    # Arrange
    users = SqlAlchemyUserRepository(db_session)
    first = users.add(_new_user("first@example.com", "First"))
    second = users.add(_new_user("second@example.com", "Second"))
    db_session.commit()

    # Act
    ids = [user.id for user in users.list_all()]

    # Assert
    assert ids == sorted(ids)
    assert ids == [first.id, second.id]


def test_category_list_all_is_ordered_by_normalized_name(db_session: Session) -> None:
    # Arrange
    categories = SqlAlchemyCategoryRepository(db_session)
    categories.add(_new_category("Zapatos"))
    categories.add(_new_category("Comida"))
    categories.add(_new_category("Alquiler"))
    db_session.commit()

    # Act
    names = [category.normalized_name for category in categories.list_all()]

    # Assert
    assert names == ["alquiler", "comida", "zapatos"]
