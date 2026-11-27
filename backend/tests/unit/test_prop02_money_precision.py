"""Property 2 de ``Money``: precisión y cota del Monto (Req 10.5).

Verifica sin biblioteca de PBT (DT14) que ``Money.from_input`` rechaza con
``MoneyError`` todo valor no finito, con más de 2 cifras decimales
significativas o mayor que 999999999999.99, y que acepta todo valor con 2 o
menos decimales dentro de la cota.

Los casos son las fronteras de la tarea 2.2, cada una como ``Decimal`` y como
texto, más ``GENERATED_CASES_PER_OUTCOME`` casos válidos y otros tantos
inválidos generados con ``random.Random(SEED)``. Los inválidos alternan entre
más de 2 decimales dentro de la cota y valores sobre la cota.
"""

import random
from decimal import Decimal

import pytest

from app.domain.exceptions.errors import MoneyError
from app.domain.value_objects.money import Money

SEED = 1005
GENERATED_CASES_PER_OUTCOME = 100

# Cota de Req 10.5, escrita aquí para no depender de ``Money.MAX``.
MAX_AMOUNT = Decimal("999999999999.99")
CENT = Decimal("0.01")

# Fronteras de la tarea 2.2 y si ``from_input`` debe aceptarlas.
BOUNDARY_VALUES = (
    ("NaN", False),
    ("Infinity", False),
    ("-Infinity", False),
    ("0.001", False),
    ("0.01", True),
    ("999999999999.99", True),
    ("999999999999.991", False),
    ("1000000000000.00", False),
)


def _case(origin: str, value: Decimal | int | str, is_valid: bool):
    """Empaqueta un caso con un id legible: origen, tipo, valor y resultado."""
    outcome = "valid" if is_valid else "invalid"
    case_id = f"{origin}-{type(value).__name__}-{value}-{outcome}"
    return pytest.param(value, is_valid, id=case_id)


def _random_length_int(rng: random.Random, max_digits: int) -> int:
    """Entero no negativo con 1 a ``max_digits`` cifras.

    Elige primero el número de cifras y luego el valor, para que los Montos
    pequeños y los grandes aparezcan con la misma frecuencia.
    """
    digits = rng.randint(1, max_digits)
    lowest = 0 if digits == 1 else 10 ** (digits - 1)
    return rng.randint(lowest, 10**digits - 1)


def _amount_within_bound(rng: random.Random) -> Decimal:
    """Monto válido: de 0 a ``MAX_AMOUNT`` con 0, 1 o 2 cifras decimales.

    Con probabilidad 1/4 cae a menos de 100.00 de la cota; si no, tiene de 1
    a 12 cifras enteras.
    """
    if rng.random() < 0.25:
        return MAX_AMOUNT - rng.randrange(10_000) * CENT
    decimals = rng.randint(0, 2)
    units = _random_length_int(rng, 12 + decimals)
    return Decimal(units).scaleb(-decimals)


def _amount_with_extra_decimals(rng: random.Random) -> Decimal:
    """Monto inválido dentro de la cota, con 3 a 10 cifras decimales.

    Suma a un Monto válido menor que la cota una fracción entre 0 y 0.01
    (exclusivos) con 1 a 8 cifras más allá de los centavos. El resultado
    nunca es múltiplo de 0.01 y queda por debajo de la cota.
    """
    base = min(_amount_within_bound(rng), MAX_AMOUNT - CENT)
    extra_digits = rng.randint(1, 8)
    fraction = Decimal(rng.randrange(1, 10**extra_digits)).scaleb(-(2 + extra_digits))
    return base + fraction


def _amount_above_bound(rng: random.Random) -> Decimal:
    """Monto inválido mayor que la cota, con 0, 1 o 2 cifras decimales.

    Con probabilidad 1/2 cae a 100.00 o menos sobre la cota; si no, tiene de
    13 a 30 cifras enteras. Desde 27, cuantizar a centavos supera la
    precisión de 28 cifras del contexto, así que la cota se debe comprobar
    antes.
    """
    if rng.random() < 0.5:
        return MAX_AMOUNT + rng.randint(1, 10_000) * CENT
    integer_digits = rng.randint(13, 30)
    integer_part = rng.randint(10 ** (integer_digits - 1), 10**integer_digits - 1)
    fraction = "".join(rng.choice("0123456789") for _ in range(rng.randint(0, 2)))
    return Decimal(f"{integer_part}.{fraction}" if fraction else str(integer_part))


def _as_input(rng: random.Random, amount: Decimal) -> Decimal | int | str:
    """Entrega el Monto como ``Decimal``, como texto o, si es entero, como ``int``."""
    forms: list[Decimal | int | str] = [amount, str(amount)]
    if amount.as_tuple().exponent == 0:
        forms.append(int(amount))
    return rng.choice(forms)


def _generated_cases() -> list:
    """Casos deterministas: la mitad válidos y la mitad inválidos.

    Cada vuelta agrega un Monto válido y uno inválido. Los inválidos alternan
    entre más de 2 cifras decimales (vueltas pares) y sobre la cota (impares).
    """
    rng = random.Random(SEED)
    cases = []
    for index in range(GENERATED_CASES_PER_OUTCOME):
        valid = _amount_within_bound(rng)
        cases.append(_case("generated", _as_input(rng, valid), True))
        if index % 2 == 0:
            invalid = _amount_with_extra_decimals(rng)
        else:
            invalid = _amount_above_bound(rng)
        cases.append(_case("generated", _as_input(rng, invalid), False))
    return cases


BOUNDARY_CASES = [
    _case("boundary", to_input(text), is_valid)
    for text, is_valid in BOUNDARY_VALUES
    for to_input in (Decimal, str)
]
GENERATED_CASES = _generated_cases()


# Feature: budgetly-backend, Property 2: Precisión y cota del Monto
# For any valor que no sea finito, tenga más de 2 cifras decimales o supere
# 999999999999.99, Money.from_input SHALL rechazarlo con un MoneyError; y for
# any valor con 2 o menos decimales dentro de la cota, SHALL aceptarlo.
# **Validates: Requirements 10.5**
@pytest.mark.parametrize(("value", "is_valid"), BOUNDARY_CASES + GENERATED_CASES)
def test_from_input_rejects_invalid_precision_or_bound_and_accepts_valid_amounts(
    value: Decimal | int | str, is_valid: bool
) -> None:
    """Un Monto inválido lanza ``MoneyError``; uno válido conserva su valor."""
    # Arrange
    expected = Decimal(value) if is_valid else MoneyError

    # Act
    try:
        outcome = Money.from_input(value).amount
    except MoneyError as error:
        outcome = type(error)

    # Assert
    assert outcome == expected
