"""Property 10: el Porcentaje_Consumido se redondea con ROUND_HALF_UP (Req 16.4).

``evaluate_budget`` informa el Porcentaje_Consumido ``spent * 100 / limit``
redondeado a 2 cifras decimales con la regla de mitad hacia arriba. La prueba
calcula el valor esperado de forma independiente: el cociente exacto con
``fractions.Fraction`` y el redondeo con aritmética entera, sin ``Decimal``
ni ``float`` en el cálculo.

Sin biblioteca de PBT (DT14): una sola prueba parametrizada con los casos de
frontera de la propiedad y con casos deterministas generados con
``random.Random`` de semilla fija. Parte de los casos generados son empates
en la tercera cifra decimal, donde la regla de redondeo decide el resultado.
"""

import random
from decimal import Decimal
from fractions import Fraction
from math import floor

import pytest

from app.domain.services.budget_evaluation import evaluate_budget
from app.domain.value_objects.money import Money

SEED = 20260410
GENERAL_CASE_COUNT = 100
TIE_CASE_COUNT = 40
# Cota del Monto (999999999999.99) en centavos.
MAX_CENTS = 99_999_999_999_999
# Dígitos de la parte entera de la cota del Monto.
MAX_INTEGER_DIGITS = 12

# Fronteras de la Property 10 como (Gasto en centavos, Límite en centavos):
# dos empates en la tercera cifra decimal (12.5 centésimas de punto
# porcentual) y un Gasto cero.
BOUNDARY_CASES = (
    (100, 80_000),
    (1, 800),
    (0, 80_000),
)
BOUNDARY_EXPECTED = {
    (100, 80_000): Decimal("0.13"),
    (1, 800): Decimal("0.13"),
    (0, 80_000): Decimal("0.00"),
}


def _expected_percentage(spent_cents: int, limit_cents: int) -> Decimal:
    """Calcula ``spent * 100 / limit`` exacto y lo redondea a 0.01 hacia arriba en la mitad.

    ``n`` es el porcentaje en centésimas de punto porcentual; como ``n`` es
    mayor o igual que cero, ``floor(n + 1/2)`` aplica la regla de mitad hacia
    arriba. El entero resultante se escala a 2 cifras decimales.
    """
    exact = Fraction(spent_cents * 100, limit_cents)
    hundredths = exact * 100
    rounded = floor(hundredths + Fraction(1, 2))
    return Decimal(rounded).scaleb(-2)


def _is_third_decimal_tie(spent_cents: int, limit_cents: int) -> bool:
    """Indica si el porcentaje exacto termina en 5 en la tercera cifra decimal."""
    return Fraction(spent_cents * 10_000, limit_cents).denominator == 2


def _random_cents(rng: random.Random, low: int = 0) -> int:
    """Devuelve centavos con una parte entera de 0 a 12 dígitos, al menos ``low``."""
    while True:
        digits = rng.randint(0, MAX_INTEGER_DIGITS)
        units = 0 if digits == 0 else rng.randint(10 ** (digits - 1), 10**digits - 1)
        cents = units * 100 + rng.randint(0, 99)
        if low <= cents <= MAX_CENTS:
            return cents


def _generate_general_cases(rng: random.Random, count: int) -> list[tuple[int, int]]:
    """Genera ``count`` pares (Gasto, Límite) en centavos con Límite positivo.

    Reparte los casos entre Gasto cero, Gasto menor que el Límite, igual al
    Límite, mayor que el Límite y los extremos (Gasto o Límite en la cota del
    Monto), para cubrir porcentajes pequeños, cercanos a 100 y muy grandes.
    """
    cases: list[tuple[int, int]] = []
    kinds = ("zero", "below", "at", "above", "max_spent", "max_limit")
    while len(cases) < count:
        kind = kinds[len(cases) % len(kinds)]
        limit = _random_cents(rng, low=1)
        if kind == "zero":
            spent = 0
        elif kind == "below":
            spent = rng.randint(0, limit - 1) if limit > 1 else 0
        elif kind == "at":
            spent = limit
        elif kind == "above":
            spent = rng.randint(limit + 1, MAX_CENTS) if limit < MAX_CENTS else limit
        elif kind == "max_spent":
            spent = MAX_CENTS
        else:
            limit = MAX_CENTS
            spent = _random_cents(rng)
        cases.append((spent, limit))
    return cases


def _generate_tie_cases(rng: random.Random, count: int) -> list[tuple[int, int]]:
    """Genera ``count`` pares cuyo porcentaje exacto termina en 5 en la tercera cifra.

    Alterna dos familias de empates, con ``q`` y ``r`` impares:

    - Gasto ``q * v`` y Límite ``20000 * v``: porcentaje ``q * 0.005``.
    - Gasto ``r * u`` y Límite ``32 * u``: porcentaje ``r * 3.125``.

    En ambas el porcentaje en centésimas es un impar dividido entre 2.
    """
    cases: list[tuple[int, int]] = []
    while len(cases) < count:
        if len(cases) % 2 == 0:
            odd = 2 * rng.randint(0, 29_999) + 1
            scale = rng.randint(1, 10 ** rng.randint(0, 8))
            spent, limit = odd * scale, 20_000 * scale
        else:
            odd = 2 * rng.randint(0, 99) + 1
            scale = rng.randint(1, 10 ** rng.randint(0, 11))
            spent, limit = odd * scale, 32 * scale
        if spent <= MAX_CENTS and limit <= MAX_CENTS:
            assert _is_third_decimal_tie(spent, limit)
            cases.append((spent, limit))
    return cases


_RNG = random.Random(SEED)
GENERAL_CASES = _generate_general_cases(_RNG, GENERAL_CASE_COUNT)
TIE_CASES = _generate_tie_cases(_RNG, TIE_CASE_COUNT)


def _cents_text(cents: int) -> str:
    """Escribe centavos como texto con 2 cifras decimales, sin ``float``."""
    return f"{cents // 100}.{cents % 100:02d}"


PERCENTAGE_CASES = [
    *(
        pytest.param(spent, limit, id=f"frontera-{_cents_text(spent)}-{_cents_text(limit)}")
        for spent, limit in BOUNDARY_CASES
    ),
    *(
        pytest.param(spent, limit, id=f"generado-{index:03d}")
        for index, (spent, limit) in enumerate(GENERAL_CASES)
    ),
    *(
        pytest.param(spent, limit, id=f"empate-{index:03d}")
        for index, (spent, limit) in enumerate(TIE_CASES)
    ),
]


# Feature: budgetly-backend, Property 10: El Porcentaje_Consumido se redondea
# con ROUND_HALF_UP. For any Gasto_Acumulado y Límite positivo, el
# Porcentaje_Consumido informado SHALL ser igual a (spent / limit * 100)
# redondeado a 2 cifras decimales con la regla ROUND_HALF_UP.
@pytest.mark.parametrize(("spent_cents", "limit_cents"), PERCENTAGE_CASES)
def test_consumed_percentage_equals_exact_fraction_rounded_half_up(
    spent_cents: int, limit_cents: int
) -> None:
    # Arrange
    limit = Money.from_cents(limit_cents)
    spent = Decimal(_cents_text(spent_cents))
    expected = _expected_percentage(spent_cents, limit_cents)

    # Act
    evaluation = evaluate_budget(limit, spent)

    # Assert
    assert evaluation.percentage == expected
    assert evaluation.percentage.as_tuple().exponent == -2


# Feature: budgetly-backend, Property 10: El Porcentaje_Consumido se redondea
# con ROUND_HALF_UP. Las fronteras tienen el resultado fijado a mano, para que
# un error en el cálculo de referencia no pase inadvertido.
@pytest.mark.parametrize(
    ("spent_cents", "limit_cents"),
    [
        pytest.param(spent, limit, id=f"frontera-{_cents_text(spent)}-{_cents_text(limit)}")
        for spent, limit in BOUNDARY_CASES
    ],
)
def test_consumed_percentage_boundaries_match_hand_computed_values(
    spent_cents: int, limit_cents: int
) -> None:
    # Arrange
    limit = Money.from_cents(limit_cents)
    spent = Decimal(_cents_text(spent_cents))
    expected = BOUNDARY_EXPECTED[(spent_cents, limit_cents)]

    # Act
    evaluation = evaluate_budget(limit, spent)

    # Assert
    assert evaluation.percentage == expected
    assert evaluation.percentage.as_tuple().exponent == -2
    assert _expected_percentage(spent_cents, limit_cents) == expected
