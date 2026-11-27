"""Pruebas de los Casos_de_Uso de Transacciones con dobles (Req 46.1 a 46.3, 46.5).

Los Repositorios y la Unidad_de_Trabajo se sustituyen por dobles
``create_autospec`` de sus ``Protocol``, de modo que cada prueba verifica el
número de llamadas y los argumentos sin Base_de_Datos.
"""

from datetime import date, datetime, timezone
from decimal import Decimal
from unittest.mock import create_autospec

import pytest

from app.application.dto import TransactionCommand
from app.application.exceptions import NotFoundError
from app.application.ports import UnitOfWork
from app.application.use_cases.transactions.create_transaction import (
    CreateTransaction,
)
from app.application.use_cases.transactions.list_transactions import (
    ListTransactions,
)
from app.application.use_cases.transactions.update_transaction import (
    UpdateTransaction,
)
from app.domain.entities.category import Category
from app.domain.entities.transaction import Transaction
from app.domain.entities.user import User
from app.domain.exceptions.errors import (
    CategoryTypeMismatchError,
    DomainError,
    InactiveCategoryError,
)
from app.domain.repositories.category_repository import CategoryRepository
from app.domain.repositories.transaction_repository import (
    TransactionFilters,
    TransactionRepository,
)
from app.domain.value_objects.category_name import CategoryName
from app.domain.value_objects.email import Email
from app.domain.value_objects.enums import MovementType, Role
from app.domain.value_objects.money import Money

_CREATED_AT = datetime(2024, 1, 1, 12, 0, tzinfo=timezone.utc)


def _user(user_id: int = 7) -> User:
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
    category_id: int = 3,
    type_: MovementType = MovementType.GASTO,
    is_active: bool = True,
) -> Category:
    return Category(
        id=category_id,
        name=CategoryName(f"Categoria {category_id}"),
        type=type_,
        description=None,
        is_active=is_active,
    )


def _command(
    category_id: int = 3,
    type_: MovementType = MovementType.GASTO,
    amount: Decimal = Decimal("125.50"),
    transaction_date: date = date(2024, 5, 10),
    description: str | None = "Almuerzo",
) -> TransactionCommand:
    return TransactionCommand(
        type=type_,
        amount=amount,
        category_id=category_id,
        transaction_date=transaction_date,
        description=description,
    )


def _doubles():
    transactions = create_autospec(TransactionRepository, instance=True)
    categories = create_autospec(CategoryRepository, instance=True)
    uow = create_autospec(UnitOfWork, instance=True)
    transactions.add.side_effect = lambda tx: tx
    transactions.update.side_effect = lambda tx: tx
    return transactions, categories, uow


# --- CreateTransaction ---


def test_create_valid_transaction_adds_owner_category_amount_and_date_then_commits():
    # Arrange
    transactions, categories, uow = _doubles()
    user = _user(user_id=7)
    categories.get_by_id.return_value = _category(category_id=3)
    command = _command(category_id=3, amount=Decimal("125.50"))
    use_case = CreateTransaction(transactions, categories, uow)

    # Act
    result = use_case.execute(user, command)

    # Assert
    categories.get_by_id.assert_called_once_with(3)
    transactions.add.assert_called_once()
    (added,), kwargs = transactions.add.call_args
    assert kwargs == {}
    assert isinstance(added, Transaction)
    assert added.id is None
    assert added.owner_id == 7
    assert added.category_id == 3
    assert added.type is MovementType.GASTO
    assert added.amount == Money(Decimal("125.50"))
    assert str(added.amount.amount) == "125.50"
    assert added.transaction_date == date(2024, 5, 10)
    assert added.description == "Almuerzo"
    uow.commit.assert_called_once_with()
    assert result is added


def test_create_with_category_of_other_type_raises_mismatch_without_add_or_commit():
    # Arrange
    transactions, categories, uow = _doubles()
    categories.get_by_id.return_value = _category(
        category_id=4, type_=MovementType.INGRESO
    )
    command = _command(category_id=4, type_=MovementType.GASTO)
    use_case = CreateTransaction(transactions, categories, uow)

    # Act
    with pytest.raises(CategoryTypeMismatchError):
        use_case.execute(_user(), command)

    # Assert
    categories.get_by_id.assert_called_once_with(4)
    transactions.add.assert_not_called()
    uow.commit.assert_not_called()


def test_create_with_inactive_category_raises_inactive_error_without_add_or_commit():
    # Arrange
    transactions, categories, uow = _doubles()
    categories.get_by_id.return_value = _category(category_id=5, is_active=False)
    command = _command(category_id=5)
    use_case = CreateTransaction(transactions, categories, uow)

    # Act
    with pytest.raises(InactiveCategoryError):
        use_case.execute(_user(), command)

    # Assert
    categories.get_by_id.assert_called_once_with(5)
    transactions.add.assert_not_called()
    uow.commit.assert_not_called()


def test_create_with_missing_category_raises_domain_error_without_add_or_commit():
    # Arrange
    transactions, categories, uow = _doubles()
    categories.get_by_id.return_value = None
    command = _command(category_id=99)
    use_case = CreateTransaction(transactions, categories, uow)

    # Act
    with pytest.raises(DomainError) as excinfo:
        use_case.execute(_user(), command)

    # Assert
    assert type(excinfo.value) is DomainError
    categories.get_by_id.assert_called_once_with(99)
    transactions.add.assert_not_called()
    uow.commit.assert_not_called()


# --- UpdateTransaction ---


def _existing_transaction(owner_id: int = 7, category_id: int = 3) -> Transaction:
    return Transaction(
        id=11,
        owner_id=owner_id,
        category_id=category_id,
        type=MovementType.GASTO,
        amount=Money(Decimal("10.00")),
        transaction_date=date(2024, 4, 1),
        description=None,
        created_at=_CREATED_AT,
    )


def test_update_foreign_transaction_raises_not_found_without_update_or_commit():
    # Arrange
    transactions, categories, uow = _doubles()
    transactions.get_for_owner.return_value = None
    user = _user(user_id=7)
    use_case = UpdateTransaction(transactions, categories, uow)

    # Act
    with pytest.raises(NotFoundError):
        use_case.execute(user, 11, _command())

    # Assert
    transactions.get_for_owner.assert_called_once_with(7, 11)
    categories.get_by_id.assert_not_called()
    transactions.update.assert_not_called()
    uow.commit.assert_not_called()


def test_update_keeping_current_inactive_category_succeeds_and_commits():
    # Arrange
    transactions, categories, uow = _doubles()
    existing = _existing_transaction(owner_id=7, category_id=3)
    transactions.get_for_owner.return_value = existing
    categories.get_by_id.return_value = _category(category_id=3, is_active=False)
    command = _command(
        category_id=3,
        amount=Decimal("80.25"),
        transaction_date=date(2024, 6, 2),
        description="Cena",
    )
    use_case = UpdateTransaction(transactions, categories, uow)

    # Act
    result = use_case.execute(_user(user_id=7), 11, command)

    # Assert
    transactions.get_for_owner.assert_called_once_with(7, 11)
    categories.get_by_id.assert_called_once_with(3)
    transactions.update.assert_called_once_with(existing)
    uow.commit.assert_called_once_with()
    assert result is existing
    assert existing.id == 11
    assert existing.owner_id == 7
    assert existing.category_id == 3
    assert existing.amount == Money(Decimal("80.25"))
    assert existing.transaction_date == date(2024, 6, 2)
    assert existing.description == "Cena"
    assert existing.created_at == _CREATED_AT


# --- ListTransactions ---


def test_list_with_start_date_after_end_date_raises_without_querying_repository():
    # Arrange
    transactions, _, _ = _doubles()
    filters = TransactionFilters(
        start_date=date(2024, 6, 1), end_date=date(2024, 5, 31)
    )
    use_case = ListTransactions(transactions)

    # Act
    with pytest.raises(DomainError):
        use_case.execute(_user(), filters)

    # Assert
    transactions.list_for_owner.assert_not_called()
