"""Prueba de la Property 3: normalización del Monto a 2 decimales (Req 10.6).

Verifica ``Money.from_input`` sin biblioteca de PBT (DT14): los casos de frontera
de la tarea 2.3 más casos deterministas generados con ``random.Random`` y semilla
fija. Cada caso trae el texto esperado del monto normalizado, armado con la parte
entera y los centavos sin usar ``quantize``, para afirmar un valor concreto.
"""

import random
from decimal import ROUND_HALF_UP, Decimal

import pytest

from app.domain.value_objects.money import Money

_CENT = Decimal("0.01")

# Semilla fija: los casos generados son los mismos en cada ejecución (DT14).
_SEED = 1006
_CASES_PER_SHAPE = 20
_NEGATIVE_RATIO = 0.25

# (entrada, texto esperado de ``Money.amount``).
_Case = tuple[Decimal | int | str, str]

# Tipo de entrada y cantidad de decimales de los casos generados. Un int no
# tiene decimales; str y Decimal llevan 0, 1 o 2. 7 formas x 20 = 140 casos.
_SHAPES: tuple[tuple[type, int], ...] = (
    (int, 0),
    (str, 0),
    (str, 1),
    (str, 2),
    (Decimal, 0),
    (Decimal, 1),
    (Decimal, 2),
)

# Fronteras citadas por la tarea 2.3.
_BOUNDARY_CASES: list[_Case] = [
    (1, "1.00"),
    (Decimal("1.5"), "1.50"),
    (Decimal("10.500"), "10.50"),
    (Decimal("0.01"), "0.01"),
    (Decimal("999999999999.99"), "999999999999.99"),
    (Decimal("1E+2"), "100.00"),
    ("25.30", "25.30"),
]


def _generate_valid_cases(seed: int) -> list[_Case]:
    """Genera valores válidos para ``from_input`` con su texto normalizado esperado.

    La parte entera tiene de 1 a 12 dígitos, así que la magnitud nunca supera
    ``Money.MAX`` (el mayor valor posible es ``999999999999.99``). Un valor
    distinto de cero sale negativo con probabilidad ``_NEGATIVE_RATIO``, porque
    ``from_input`` acepta cero y negativos; la positividad la exige
    ``Money.positive`` (Property 1). El texto esperado completa los centavos con
    ceros a la derecha: ``"7.5"`` produce ``"7.50"`` y ``7`` produce ``"7.00"``.
    """
    rng = random.Random(seed)
    cases: list[_Case] = []
    for kind, decimals in _SHAPES:
        for _ in range(_CASES_PER_SHAPE):
            whole = rng.randrange(10 ** rng.randint(1, 12))
            fraction = rng.randrange(10**decimals)
            nonzero = whole > 0 or fraction > 0
            sign = "-" if rng.random() < _NEGATIVE_RATIO and nonzero else ""
            text = f"{sign}{whole}"
            if decimals > 0:
                text += f".{fraction:0{decimals}d}"
            cents = fraction * 10 ** (2 - decimals)
            cases.append((kind(text), f"{sign}{whole}.{cents:02d}"))
    return cases


_GENERATED_CASES = _generate_valid_cases(_SEED)
_CASES = _BOUNDARY_CASES + _GENERATED_CASES


# Feature: budgetly-backend, Property 3: Normalización del Monto a 2 decimales conservando el valor
# For any valor Decimal válido, el Money resultante SHALL tener exactamente 2 cifras
# decimales y un valor numérico igual al valor de entrada cuantizado con ROUND_HALF_UP.
# **Validates: Requirements 10.6**
@pytest.mark.parametrize(
    ("value", "expected_text"),
    _CASES,
    ids=[f"{type(value).__name__}-{value}" for value, _ in _CASES],
)
def test_from_input_normalizes_valid_amount_to_two_decimals_keeping_its_value(
    value: Decimal | int | str, expected_text: str
) -> None:
    """Un Monto válido queda con 2 decimales y el valor de la entrada cuantizada."""
    # Arrange
    received = Decimal(value)
    quantized = received.quantize(_CENT, rounding=ROUND_HALF_UP)

    # Act
    money = Money.from_input(value)

    # Assert
    assert money.amount.as_tuple().exponent == -2
    assert money.amount == quantized
    assert money.amount == received
    assert str(money.amount) == expected_text
