"""Property 4: round trip del Monto en centavos (Req 10.7, 42.6).

La Base_de_Datos guarda cada Monto y cada Límite como un entero de centavos
(DT1). La prueba comprueba que ``Money.to_cents`` devuelve un ``int`` con el
número de centavos y que ``Money.from_cents`` reconstruye un ``Money`` igual
al original, con el mismo ``Decimal`` y exponente ``-2``.

Sin biblioteca de PBT (DT14): una sola prueba parametrizada con los casos de
frontera de la propiedad y con 100 casos deterministas generados con
``random.Random`` de semilla fija.
"""

import random
from decimal import Decimal

import pytest

from app.domain.value_objects.money import Money

SEED = 20260404
GENERATED_CASE_COUNT = 100
# Dígitos de la parte entera de la cota del Monto (999999999999.99).
MAX_INTEGER_DIGITS = 12

# Fronteras de la Property 4 como (Monto, centavos esperados): el menor Monto
# positivo, un Monto sin centavos y la cota superior del Monto.
BOUNDARY_CASES = (
    ("0.01", 1),
    ("1.00", 100),
    ("999999999999.99", 99_999_999_999_999),
)


def _generate_cases(seed: int, count: int) -> list[tuple[str, int]]:
    """Genera ``count`` Montos positivos distintos como (texto, centavos esperados).

    La parte entera tiene de 0 a 12 dígitos, para cubrir Montos pequeños y
    grandes; un sorteo uniforme sobre todo el rango daría casi siempre Montos
    de 12 dígitos enteros. La parte decimal tiene 2, 1 o 0 cifras
    significativas (``x.37``, ``x.30``, ``x.00``), porque los ceros finales
    son donde un error de exponente se nota. Los centavos esperados se
    calculan con enteros, sin ``float`` y sin usar ``Money``. Se omiten las
    fronteras y los valores repetidos.
    """
    rng = random.Random(seed)
    seen = {cents for _, cents in BOUNDARY_CASES}
    cases: list[tuple[str, int]] = []
    while len(cases) < count:
        digits = rng.randint(0, MAX_INTEGER_DIGITS)
        units = 0 if digits == 0 else rng.randint(10 ** (digits - 1), 10**digits - 1)
        step = rng.choice((1, 10, 100))
        rest = rng.randrange(0, 100, step)
        cents = units * 100 + rest
        if cents == 0 or cents in seen:
            continue
        seen.add(cents)
        cases.append((f"{units}.{rest:02d}", cents))
    return cases


GENERATED_CASES = _generate_cases(SEED, GENERATED_CASE_COUNT)

ROUND_TRIP_CASES = [
    *(
        pytest.param(text, cents, id=f"frontera-{text}")
        for text, cents in BOUNDARY_CASES
    ),
    *(
        pytest.param(text, cents, id=f"generado-{index:03d}-{text}")
        for index, (text, cents) in enumerate(GENERATED_CASES)
    ),
]


# Feature: budgetly-backend, Property 4: Round trip de Monto en centavos.
# For any Money válido m, Money.from_cents(m.to_cents()) SHALL producir un
# Money igual a m.
@pytest.mark.parametrize(("amount_text", "expected_cents"), ROUND_TRIP_CASES)
def test_money_round_trip_through_cents_returns_int_and_restores_equal_money(
    amount_text: str, expected_cents: int
) -> None:
    # Arrange
    money = Money.positive(Decimal(amount_text))

    # Act
    cents = money.to_cents()
    restored = Money.from_cents(cents)

    # Assert
    assert type(cents) is int
    assert cents == expected_cents
    assert restored == money
    assert restored.amount.as_tuple() == money.amount.as_tuple()
    assert restored.amount.as_tuple().exponent == -2
