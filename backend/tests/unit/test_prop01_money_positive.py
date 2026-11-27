"""Property 1: el Monto y el Límite deben ser positivos (Req 10.4, 14.2).

La prueba comprueba que ``Money.positive`` rechaza con ``MoneyError`` todo
valor menor o igual que cero, y que ``Transaction.create`` y
``Budget.create`` también lo rechazan con ``MoneyError`` cuando reciben un
``Money`` válido para ``Money.from_input`` pero no mayor que cero. Los demás
argumentos de cada creación son válidos, de modo que el único motivo de
rechazo es el Monto o el Límite.

Sin biblioteca de PBT (DT14): pruebas parametrizadas con los casos de
frontera de la propiedad y con 100 casos deterministas generados con
``random.Random`` de semilla fija.
"""

import random
from datetime import date
from decimal import Decimal

import pytest

from app.domain.entities.budget import Budget
from app.domain.entities.category import Category
from app.domain.entities.transaction import Transaction
from app.domain.exceptions.errors import MoneyError
from app.domain.value_objects.category_name import CategoryName
from app.domain.value_objects.enums import MovementType
from app.domain.value_objects.money import Money
from app.domain.value_objects.period import Period

SEED = 20260401
GENERATED_CASE_COUNT = 100
# Dígitos de la parte entera de la cota del Monto (999999999999.99).
MAX_INTEGER_DIGITS = 12

# Fronteras de la Property 1: el cero con y sin decimales, el cero negativo,
# el mayor valor negativo y el menor valor admitido por Money.from_input.
BOUNDARY_CASES = (
    "0",
    "0.00",
    "-0",
    "-0.01",
    "-999999999999.99",
)


def _generate_cases(seed: int, count: int) -> list[str]:
    """Genera ``count`` textos distintos de valores menores que cero.

    La parte entera tiene de 0 a 12 dígitos, para cubrir valores pequeños y
    cercanos a ``-MAX``; un sorteo uniforme sobre todo el rango daría casi
    siempre 12 dígitos enteros. El texto tiene 0, 1 o 2 cifras decimales
    (``-12``, ``-12.3``, ``-12.34``), siempre dentro de ``-MAX``. Se omiten
    los valores nulos, las fronteras y los repetidos.
    """
    rng = random.Random(seed)
    seen = {Decimal(text) for text in BOUNDARY_CASES}
    cases: list[str] = []
    while len(cases) < count:
        digits = rng.randint(0, MAX_INTEGER_DIGITS)
        units = 0 if digits == 0 else rng.randint(10 ** (digits - 1), 10**digits - 1)
        decimals = rng.choice((0, 1, 2))
        if decimals == 0:
            text = f"-{units}"
        else:
            fraction = rng.randrange(0, 10**decimals)
            text = f"-{units}.{fraction:0{decimals}d}"
        value = Decimal(text)
        if value == 0 or value in seen:
            continue
        seen.add(value)
        cases.append(text)
    return cases


GENERATED_CASES = _generate_cases(SEED, GENERATED_CASE_COUNT)

NON_POSITIVE_CASES = [
    *(pytest.param(text, id=f"frontera-{text}") for text in BOUNDARY_CASES),
    *(
        pytest.param(text, id=f"generado-{index:03d}-{text}")
        for index, text in enumerate(GENERATED_CASES)
    ),
]


def _expense_category() -> Category:
    """Devuelve una Categoría de GASTO persistida, válida para ambas creaciones."""
    return Category(
        id=1,
        name=CategoryName.create("Comida"),
        type=MovementType.GASTO,
        description=None,
        is_active=True,
    )


# Feature: budgetly-backend, Property 1: Monto y Límite deben ser positivos.
# For any valor Decimal menor o igual que cero, Money.positive SHALL
# rechazarlo con un MoneyError, tanto al crear una Transacción como al crear
# un Presupuesto.
@pytest.mark.parametrize("value_text", NON_POSITIVE_CASES)
def test_money_positive_rejects_value_less_than_or_equal_to_zero(
    value_text: str,
) -> None:
    # Arrange
    value = Decimal(value_text)

    # Act
    with pytest.raises(MoneyError) as exc_info:
        Money.positive(value)

    # Assert
    assert exc_info.type is MoneyError


# Feature: budgetly-backend, Property 1: Monto y Límite deben ser positivos.
@pytest.mark.parametrize("value_text", NON_POSITIVE_CASES)
def test_transaction_create_rejects_amount_less_than_or_equal_to_zero(
    value_text: str,
) -> None:
    # Arrange
    amount = Money.from_input(Decimal(value_text))
    category = _expense_category()

    # Act
    with pytest.raises(MoneyError) as exc_info:
        Transaction.create(
            owner_id=1,
            category=category,
            type=MovementType.GASTO,
            amount=amount,
            transaction_date=date(2026, 4, 15),
            description=None,
        )

    # Assert
    assert exc_info.type is MoneyError


# Feature: budgetly-backend, Property 1: Monto y Límite deben ser positivos.
@pytest.mark.parametrize("value_text", NON_POSITIVE_CASES)
def test_budget_create_rejects_limit_less_than_or_equal_to_zero(
    value_text: str,
) -> None:
    # Arrange
    limit = Money.from_input(Decimal(value_text))
    category = _expense_category()

    # Act
    with pytest.raises(MoneyError) as exc_info:
        Budget.create(
            owner_id=1,
            category=category,
            limit=limit,
            period=Period.create(4, 2026),
        )

    # Assert
    assert exc_info.type is MoneyError


def test_generated_cases_are_distinct_non_positive_and_within_bound() -> None:
    # Arrange
    values = [Decimal(text) for text in GENERATED_CASES]

    # Act
    exponents = {value.as_tuple().exponent for value in values}

    # Assert
    assert len(values) == GENERATED_CASE_COUNT
    assert len(set(values)) == GENERATED_CASE_COUNT
    assert all(-Money.MAX <= value < 0 for value in values)
    assert exponents <= {0, -1, -2}
