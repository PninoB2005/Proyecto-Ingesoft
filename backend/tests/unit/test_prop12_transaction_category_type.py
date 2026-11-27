"""Property 12: coherencia de Tipo_de_Movimiento entre Transacción y Categoría (Req 11.2).

Una Transacción solo puede asociarse a una Categoría de su mismo
Tipo_de_Movimiento. La prueba comprueba que ``Transaction.create`` y
``Transaction.update`` aceptan la Transacción cuando el tipo de la
Transacción y el de la Categoría coinciden y la rechazan con
``CategoryTypeMismatchError`` cuando difieren. Una modificación rechazada
deja la Transacción sin cambios.

Sin biblioteca de PBT (DT14): las 4 combinaciones de ``MovementType`` como
fronteras y 100 casos deterministas generados con ``random.Random`` de
semilla fija (tipos, Monto y Fecha_de_Transacción al azar).
"""

import dataclasses
import random
from datetime import date
from decimal import Decimal

import pytest

from app.domain.entities.category import Category
from app.domain.entities.transaction import Transaction
from app.domain.exceptions.errors import CategoryTypeMismatchError
from app.domain.value_objects.category_name import CategoryName
from app.domain.value_objects.enums import MovementType
from app.domain.value_objects.money import Money

SEED = 20260412
GENERATED_CASE_COUNT = 100

OWNER_ID = 7
ORIGINAL_CATEGORY_ID = 1
NEW_CATEGORY_ID = 2

# Rango_de_Fechas_Soportado (Req 12.1) y cota del Monto (Req 10.5), escritos
# aquí para no depender de las constantes del dominio.
MIN_DATE = date(2000, 1, 1)
MAX_DATE = date(2100, 12, 31)
MAX_CENTS = 99_999_999_999_999
MAX_AMOUNT_DIGITS = len(str(MAX_CENTS))

MOVEMENT_TYPES = (MovementType.INGRESO, MovementType.GASTO)

# Las 4 combinaciones (tipo de la Transacción, tipo de la Categoría). Cada una
# usa un extremo del Monto y del Rango_de_Fechas_Soportado.
BOUNDARY_CASES = (
    (MovementType.INGRESO, MovementType.INGRESO, "0.01", MIN_DATE),
    (MovementType.GASTO, MovementType.GASTO, "999999999999.99", MAX_DATE),
    (MovementType.INGRESO, MovementType.GASTO, "999999999999.99", MIN_DATE),
    (MovementType.GASTO, MovementType.INGRESO, "0.01", MAX_DATE),
)


def _category(category_id: int, movement_type: MovementType) -> Category:
    """Crea una Categoría activa y persistida del Tipo_de_Movimiento indicado."""
    return Category(
        id=category_id,
        name=CategoryName.create(f"Categoría {movement_type.value}"),
        type=movement_type,
        description=None,
        is_active=True,
    )


def _random_amount(rng: random.Random) -> str:
    """Genera un Monto positivo de hasta 2 decimales y como mucho ``MAX_CENTS``.

    Elige primero cuántas cifras tiene el valor en centavos, para que salgan
    tanto Montos pequeños como cercanos a la cota, y lo escribe como texto.
    """
    digits = rng.randint(1, MAX_AMOUNT_DIGITS)
    cents = rng.randint(1, min(10**digits - 1, MAX_CENTS))
    return f"{cents // 100}.{cents % 100:02d}"


def _random_date(rng: random.Random) -> date:
    """Genera una fecha al azar dentro del Rango_de_Fechas_Soportado."""
    ordinal = rng.randint(MIN_DATE.toordinal(), MAX_DATE.toordinal())
    return date.fromordinal(ordinal)


def _generate_cases(
    seed: int, count: int
) -> list[tuple[MovementType, MovementType, str, date]]:
    """Genera ``count`` casos (tipo de Transacción, tipo de Categoría, Monto, fecha)."""
    rng = random.Random(seed)
    return [
        (
            rng.choice(MOVEMENT_TYPES),
            rng.choice(MOVEMENT_TYPES),
            _random_amount(rng),
            _random_date(rng),
        )
        for _ in range(count)
    ]


GENERATED_CASES = _generate_cases(SEED, GENERATED_CASE_COUNT)


def _case_id(
    prefix: str, transaction_type: MovementType, category_type: MovementType
) -> str:
    """Identificador legible de un caso: origen y combinación de tipos."""
    return f"{prefix}-{transaction_type.value}-con-{category_type.value}"


TYPE_CASES = [
    *(
        pytest.param(*case, id=_case_id("frontera", case[0], case[1]))
        for case in BOUNDARY_CASES
    ),
    *(
        pytest.param(*case, id=_case_id(f"generado-{index:03d}", case[0], case[1]))
        for index, case in enumerate(GENERATED_CASES)
    ),
]


def _existing_transaction() -> Transaction:
    """Crea una Transacción válida y persistida, de tipo INGRESO, para modificarla."""
    transaction = Transaction.create(
        owner_id=OWNER_ID,
        category=_category(ORIGINAL_CATEGORY_ID, MovementType.INGRESO),
        type=MovementType.INGRESO,
        amount=Money.positive("100.00"),
        transaction_date=date(2026, 1, 15),
        description="Transacción original",
    )
    return dataclasses.replace(transaction, id=1)


# Feature: budgetly-backend, Property 12: Coherencia de Tipo_de_Movimiento
# entre Transacción y Categoría
# For any combinación de Tipo_de_Movimiento de Transacción y de Categoría,
# Transaction.create SHALL aceptar la Transacción cuando ambos tipos coinciden
# y rechazarla con un Error_de_Regla_de_Negocio cuando difieren.
# **Validates: Requirements 11.2**
@pytest.mark.parametrize(
    ("transaction_type", "category_type", "amount", "transaction_date"), TYPE_CASES
)
def test_create_accepts_matching_category_type_and_rejects_mismatch(
    transaction_type: MovementType,
    category_type: MovementType,
    amount: str,
    transaction_date: date,
) -> None:
    """``create`` acepta tipos iguales y lanza ``CategoryTypeMismatchError`` si difieren."""
    # Arrange
    category = _category(NEW_CATEGORY_ID, category_type)
    money = Money.positive(amount)

    def create() -> Transaction:
        return Transaction.create(
            owner_id=OWNER_ID,
            category=category,
            type=transaction_type,
            amount=money,
            transaction_date=transaction_date,
            description=None,
        )

    if transaction_type == category_type:
        # Act
        transaction = create()

        # Assert
        assert transaction.type is transaction_type
        assert transaction.amount == money
        assert transaction.amount.amount == Decimal(amount)
        assert transaction.transaction_date == transaction_date
        assert transaction.category_id == NEW_CATEGORY_ID
        assert transaction.owner_id == OWNER_ID
    else:
        # Act
        with pytest.raises(CategoryTypeMismatchError) as error:
            create()

        # Assert
        assert type(error.value) is CategoryTypeMismatchError


# Feature: budgetly-backend, Property 12: Coherencia de Tipo_de_Movimiento
# entre Transacción y Categoría
# La misma regla se aplica al modificar una Transacción existente: una
# modificación rechazada deja la Transacción sin cambios.
# **Validates: Requirements 11.2**
@pytest.mark.parametrize(
    ("transaction_type", "category_type", "amount", "transaction_date"), TYPE_CASES
)
def test_update_accepts_matching_category_type_and_rejects_mismatch_unchanged(
    transaction_type: MovementType,
    category_type: MovementType,
    amount: str,
    transaction_date: date,
) -> None:
    """``update`` aplica tipos iguales y, si difieren, lanza el error sin cambiar nada."""
    # Arrange
    transaction = _existing_transaction()
    original = dataclasses.replace(transaction)
    category = _category(NEW_CATEGORY_ID, category_type)
    money = Money.positive(amount)

    def update() -> None:
        transaction.update(
            category=category,
            type=transaction_type,
            amount=money,
            transaction_date=transaction_date,
            description="Transacción modificada",
        )

    if transaction_type == category_type:
        # Act
        update()

        # Assert
        assert transaction.type is transaction_type
        assert transaction.amount == money
        assert transaction.transaction_date == transaction_date
        assert transaction.category_id == NEW_CATEGORY_ID
        assert transaction.description == "Transacción modificada"
        assert transaction.id == original.id
        assert transaction.owner_id == original.owner_id
        assert transaction.created_at == original.created_at
    else:
        # Act
        with pytest.raises(CategoryTypeMismatchError) as error:
            update()

        # Assert
        assert type(error.value) is CategoryTypeMismatchError
        assert transaction == original
