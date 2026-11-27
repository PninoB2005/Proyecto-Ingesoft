"""Pruebas unitarias de las entidades del Dominio (tarea 3.8).

Verifican con casos concretos y de frontera las reglas de ``User`` (Req 1.2
a 1.4, 2.1, 2.2, 4.1), ``Category`` (Req 6.2, 6.3, 6.5, 6.7, 8.3),
``Transaction`` (Req 10.9, 12.1, 13.1, 13.5), ``Budget`` (Req 14.2, 14.6) y
la regla de asignación ``ensure_assignable_category`` (Req 11.3, 14.7).

Cada prueba sigue las secciones Arrange, Act y Assert (Req 45.4), tiene un
nombre que indica la regla y el resultado esperado (Req 45.5) y afirma un
valor, un estado o el tipo concreto de la excepción (Req 45.6). No usan
Base_de_Datos, servidor HTTP ni red (Req 45.3).
"""

from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from app.domain.entities.budget import Budget
from app.domain.entities.category import Category
from app.domain.entities.transaction import Transaction
from app.domain.entities.user import User
from app.domain.exceptions.errors import (
    CategoryNameError,
    CategoryTypeMismatchError,
    DomainError,
    InactiveCategoryError,
    MoneyError,
    MovementTypeError,
    OwnershipError,
    TransactionDateError,
    UserNameError,
)
from app.domain.services.category_assignment import ensure_assignable_category
from app.domain.value_objects.category_name import CategoryName
from app.domain.value_objects.email import Email
from app.domain.value_objects.enums import MovementType, Role
from app.domain.value_objects.money import Money
from app.domain.value_objects.period import Period

PASSWORD_HASH = "$2b$12$abcdefghijklmnopqrstuv"


def _expense_category(category_id: int = 1, is_active: bool = True) -> Category:
    """Devuelve una Categoría ``GASTO`` persistida con el Identificador indicado."""
    return Category(
        id=category_id,
        name=CategoryName.create("Comida"),
        type=MovementType.GASTO,
        description=None,
        is_active=is_active,
    )


def _income_category() -> Category:
    """Devuelve una Categoría ``INGRESO`` persistida."""
    return Category(
        id=2,
        name=CategoryName.create("Salario"),
        type=MovementType.INGRESO,
        description=None,
        is_active=True,
    )


def _create_transaction(**overrides: object) -> Transaction:
    """Crea una Transacción válida y aplica los valores de ``overrides``."""
    values: dict[str, object] = {
        "owner_id": 3,
        "category": _expense_category(),
        "type": MovementType.GASTO,
        "amount": Money.positive(Decimal("10.00")),
        "transaction_date": date(2026, 4, 1),
        "description": None,
    }
    values.update(overrides)
    return Transaction.create(**values)  # type: ignore[arg-type]


# --- User: Usuario (Req 1.2 a 1.4, 2.1, 2.2, 4.1) ---


def test_user_create_without_role_assigns_user_role() -> None:
    """Un Usuario creado sin Rol recibe el Rol ``USER`` (Req 1.2)."""
    # Arrange
    email = Email.create("ana@example.com")

    # Act
    user = User.create(name="Ana", email=email, password_hash=PASSWORD_HASH)

    # Assert
    assert user.role is Role.USER


def test_user_create_with_invalid_role_raises_domain_error() -> None:
    """Un Rol distinto de ``USER`` y ``ADMIN`` lanza ``DomainError`` (Req 1.3)."""
    # Arrange
    email = Email.create("ana@example.com")

    # Act
    with pytest.raises(DomainError) as exc_info:
        User.create(
            name="Ana", email=email, password_hash=PASSWORD_HASH, role="SUPERUSER"
        )

    # Assert
    assert exc_info.type is DomainError


def test_user_create_starts_active() -> None:
    """Un Usuario nuevo queda con Estado_Activo verdadero (Req 1.4)."""
    # Arrange
    email = Email.create("ana@example.com")

    # Act
    user = User.create(name="Ana", email=email, password_hash=PASSWORD_HASH)

    # Assert
    assert user.is_active is True


def test_user_create_trims_surrounding_spaces_from_name() -> None:
    """El nombre se guarda sin espacios iniciales ni finales (Req 2.1)."""
    # Arrange
    email = Email.create("ana@example.com")

    # Act
    user = User.create(name="  Ana Pérez  ", email=email, password_hash=PASSWORD_HASH)

    # Assert
    assert user.name == "Ana Pérez"


def test_user_create_with_101_character_name_raises_user_name_error() -> None:
    """Un nombre de 101 caracteres lanza ``UserNameError`` (Req 2.2)."""
    # Arrange
    email = Email.create("ana@example.com")
    long_name = "a" * 101

    # Act
    with pytest.raises(UserNameError) as exc_info:
        User.create(name=long_name, email=email, password_hash=PASSWORD_HASH)

    # Assert
    assert exc_info.type is UserNameError


def test_user_set_active_false_deactivates_user() -> None:
    """``set_active(False)`` deja el Estado_Activo en falso (Req 4.1)."""
    # Arrange
    user = User.create(
        name="Ana", email=Email.create("ana@example.com"), password_hash=PASSWORD_HASH
    )

    # Act
    user.set_active(False)

    # Assert
    assert user.is_active is False


# --- Category: Categoría (Req 6.2, 6.3, 6.5, 6.7, 8.3) ---


def test_category_create_with_invalid_type_raises_movement_type_error() -> None:
    """Un tipo distinto de ``INGRESO`` y ``GASTO`` lanza ``MovementTypeError`` (Req 6.2)."""
    # Arrange
    invalid_type = "AHORRO"

    # Act
    with pytest.raises(MovementTypeError) as exc_info:
        Category.create(name="Comida", type=invalid_type, description=None)

    # Assert
    assert exc_info.type is MovementTypeError


def test_category_create_with_empty_name_raises_category_name_error() -> None:
    """Un nombre vacío tras recortar lanza ``CategoryNameError`` (Req 6.5)."""
    # Arrange
    blank_name = "   "

    # Act
    with pytest.raises(CategoryNameError) as exc_info:
        Category.create(name=blank_name, type=MovementType.GASTO, description=None)

    # Assert
    assert exc_info.type is CategoryNameError


def test_category_create_with_51_character_name_raises_category_name_error() -> None:
    """Un nombre de 51 caracteres lanza ``CategoryNameError`` (Req 6.5)."""
    # Arrange
    long_name = "c" * 51

    # Act
    with pytest.raises(CategoryNameError) as exc_info:
        Category.create(name=long_name, type=MovementType.GASTO, description=None)

    # Assert
    assert exc_info.type is CategoryNameError


def test_category_create_with_256_character_description_raises_domain_error() -> None:
    """Una descripción de 256 caracteres lanza ``DomainError`` (Req 6.7)."""
    # Arrange
    long_description = "d" * 256

    # Act
    with pytest.raises(DomainError) as exc_info:
        Category.create(
            name="Comida", type=MovementType.GASTO, description=long_description
        )

    # Assert
    assert exc_info.type is DomainError


def test_category_create_starts_active() -> None:
    """Una Categoría nueva queda activa (Req 6.3)."""
    # Arrange
    name = "Comida"

    # Act
    category = Category.create(name=name, type=MovementType.GASTO, description=None)

    # Assert
    assert category.is_active is True


def test_category_update_keeps_id_and_applies_new_values() -> None:
    """``update`` conserva el Identificador y aplica los valores nuevos (Req 8.3)."""
    # Arrange
    category = _expense_category(category_id=7)

    # Act
    category.update(
        name="Salario",
        type=MovementType.INGRESO,
        description="Pago mensual",
        is_active=False,
    )

    # Assert
    assert category.id == 7
    assert category.name.value == "Salario"
    assert category.type is MovementType.INGRESO
    assert category.description == "Pago mensual"
    assert category.is_active is False


# --- Transaction: Transacción (Req 10.9, 12.1, 13.1, 13.5) ---


def test_transaction_create_with_256_character_description_raises_domain_error() -> None:
    """Una descripción de 256 caracteres lanza ``DomainError`` (Req 10.9)."""
    # Arrange
    long_description = "t" * 256

    # Act
    with pytest.raises(DomainError) as exc_info:
        _create_transaction(description=long_description)

    # Assert
    assert exc_info.type is DomainError


def test_transaction_create_with_zero_owner_id_raises_ownership_error() -> None:
    """Un Identificador del Propietario igual a 0 lanza ``OwnershipError`` (Req 13.1)."""
    # Arrange
    owner_id = 0

    # Act
    with pytest.raises(OwnershipError) as exc_info:
        _create_transaction(owner_id=owner_id)

    # Assert
    assert exc_info.type is OwnershipError


def test_transaction_create_with_negative_owner_id_raises_ownership_error() -> None:
    """Un Identificador del Propietario negativo lanza ``OwnershipError`` (Req 13.1)."""
    # Arrange
    owner_id = -4

    # Act
    with pytest.raises(OwnershipError) as exc_info:
        _create_transaction(owner_id=owner_id)

    # Assert
    assert exc_info.type is OwnershipError


def test_transaction_create_with_date_before_2000_raises_transaction_date_error() -> None:
    """La fecha 1999-12-31 queda fuera del rango y lanza ``TransactionDateError`` (Req 12.1)."""
    # Arrange
    too_early = date(1999, 12, 31)

    # Act
    with pytest.raises(TransactionDateError) as exc_info:
        _create_transaction(transaction_date=too_early)

    # Assert
    assert exc_info.type is TransactionDateError


def test_transaction_create_with_date_after_2100_raises_transaction_date_error() -> None:
    """La fecha 2101-01-01 queda fuera del rango y lanza ``TransactionDateError`` (Req 12.1)."""
    # Arrange
    too_late = date(2101, 1, 1)

    # Act
    with pytest.raises(TransactionDateError) as exc_info:
        _create_transaction(transaction_date=too_late)

    # Assert
    assert exc_info.type is TransactionDateError


def test_transaction_update_keeps_id_owner_and_created_at() -> None:
    """``update`` conserva Identificador, Propietario y Fecha_de_Creación (Req 13.5)."""
    # Arrange
    created_at = datetime(2026, 4, 1, 12, 0, tzinfo=timezone.utc)
    transaction = Transaction(
        id=5,
        owner_id=3,
        category_id=1,
        type=MovementType.GASTO,
        amount=Money.positive(Decimal("10.00")),
        transaction_date=date(2026, 4, 1),
        description=None,
        created_at=created_at,
    )

    # Act
    transaction.update(
        category=_expense_category(category_id=9),
        type=MovementType.GASTO,
        amount=Money.positive(Decimal("25.50")),
        transaction_date=date(2026, 5, 15),
        description="Cena",
    )

    # Assert
    assert transaction.id == 5
    assert transaction.owner_id == 3
    assert transaction.created_at == created_at
    assert transaction.category_id == 9
    assert transaction.amount == Money.positive(Decimal("25.50"))
    assert transaction.transaction_date == date(2026, 5, 15)
    assert transaction.description == "Cena"


# --- Budget: Presupuesto (Req 14.2, 14.6) ---


def test_budget_create_with_income_category_raises_category_type_mismatch_error() -> None:
    """Una Categoría ``INGRESO`` lanza ``CategoryTypeMismatchError`` (Req 14.6)."""
    # Arrange
    income_category = _income_category()

    # Act
    with pytest.raises(CategoryTypeMismatchError) as exc_info:
        Budget.create(
            owner_id=3,
            category=income_category,
            limit=Money.positive(Decimal("500.00")),
            period=Period.create(4, 2026),
        )

    # Assert
    assert exc_info.type is CategoryTypeMismatchError


def test_budget_create_with_zero_limit_raises_money_error() -> None:
    """Un Límite igual a cero lanza ``MoneyError`` (Req 14.2)."""
    # Arrange
    zero_limit = Money.from_input(Decimal("0"))

    # Act
    with pytest.raises(MoneyError) as exc_info:
        Budget.create(
            owner_id=3,
            category=_expense_category(),
            limit=zero_limit,
            period=Period.create(4, 2026),
        )

    # Assert
    assert exc_info.type is MoneyError


# --- ensure_assignable_category (Req 11.3, 14.7) ---


def test_ensure_assignable_category_with_inactive_category_raises_inactive_category_error() -> None:
    """Una Categoría inactiva lanza ``InactiveCategoryError`` (Req 11.3, 14.7)."""
    # Arrange
    inactive_category = _expense_category(is_active=False)

    # Act
    with pytest.raises(InactiveCategoryError) as exc_info:
        ensure_assignable_category(inactive_category)

    # Assert
    assert exc_info.type is InactiveCategoryError
