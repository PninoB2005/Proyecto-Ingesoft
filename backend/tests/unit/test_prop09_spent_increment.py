"""Property 9: el Gasto_Acumulado crece exactamente en el Monto agregado (Req 16.3).

Para un Presupuesto, un conjunto ``S`` de Transacciones ``GASTO`` de su
Propietario, en su Categoría y dentro de su Período, y una Transacción
adicional ``t`` del mismo espacio, ``accumulate_spent(budget, S + [t])`` debe
ser exactamente ``accumulate_spent(budget, S) + t.amount.amount`` y conservar
2 cifras decimales.

Sin biblioteca de PBT (DT14): una prueba parametrizada con las fronteras
(``S`` vacío, ``t`` de ``0.01`` y ``t`` de ``999999999999.99``) y con 100
casos generados con ``random.Random`` de semilla fija. Los Montos cercanos a
``Money.MAX`` hacen que la suma supere ``Money.MAX``; el Gasto_Acumulado es un
``Decimal`` y debe seguir siendo exacto.
"""

import random
from datetime import date
from decimal import Decimal

import pytest

from app.domain.entities.budget import Budget
from app.domain.entities.transaction import Transaction
from app.domain.services.budget_evaluation import accumulate_spent
from app.domain.value_objects.enums import MovementType
from app.domain.value_objects.money import Money
from app.domain.value_objects.period import Period

SEED = 20260916
GENERATED_CASE_COUNT = 100
MAX_SET_SIZE = 20
MIN_CENTS = 1
MAX_CENTS = int(Money.MAX * 100)
SMALL_MAX_CENTS = 1_000_000_00

# Un caso es (owner_id, category_id, month, year, [(día, centavos)] de S,
# (día, centavos) de t).
CaseSpec = tuple[int, int, int, int, list[tuple[int, int]], tuple[int, int]]


def _random_cents(rng: random.Random) -> int:
    """Centavos de un Monto: pequeño, de todo el rango o cercano a ``Money.MAX``."""
    kind = rng.randrange(3)
    if kind == 0:
        return rng.randint(MIN_CENTS, SMALL_MAX_CENTS)
    if kind == 1:
        return rng.randint(MIN_CENTS, MAX_CENTS)
    return rng.randint(MAX_CENTS - 1_000_00, MAX_CENTS)


def _random_day(rng: random.Random, month: int, year: int) -> int:
    """Día aleatorio dentro del mes indicado, años bisiestos incluidos."""
    last_day = Period.create(month, year).last_day().day
    return rng.randint(1, last_day)


def _generate_cases(seed: int, count: int) -> list[CaseSpec]:
    """Genera ``count`` casos reproducibles con la semilla ``seed``."""
    rng = random.Random(seed)
    cases: list[CaseSpec] = []
    for _ in range(count):
        owner_id = rng.randint(1, 10_000)
        category_id = rng.randint(1, 10_000)
        month = rng.randint(1, 12)
        year = rng.randint(Period.MIN_YEAR, Period.MAX_YEAR)
        size = rng.randint(0, MAX_SET_SIZE)
        set_specs = [
            (_random_day(rng, month, year), _random_cents(rng)) for _ in range(size)
        ]
        extra_spec = (_random_day(rng, month, year), _random_cents(rng))
        cases.append((owner_id, category_id, month, year, set_specs, extra_spec))
    return cases


BOUNDARY_CASES: list[tuple[str, CaseSpec]] = [
    ("s-vacio", (1, 1, 1, 2000, [], (1, 12345))),
    ("s-vacio-t-maximo", (3, 4, 12, 2100, [], (31, MAX_CENTS))),
    ("t-minimo", (5, 9, 2, 2024, [(1, 1000), (29, 250)], (15, MIN_CENTS))),
    (
        "t-maximo-con-s-cercano-al-maximo",
        (8, 2, 6, 2050, [(1, MAX_CENTS), (30, MAX_CENTS - 1)], (30, MAX_CENTS)),
    ),
]

GENERATED_CASES = _generate_cases(SEED, GENERATED_CASE_COUNT)

ALL_CASES = [spec for _, spec in BOUNDARY_CASES] + GENERATED_CASES
ALL_IDS = [name for name, _ in BOUNDARY_CASES] + [
    f"generado-{index:03d}" for index in range(GENERATED_CASE_COUNT)
]


def _expense(owner_id: int, category_id: int, tx_date: date, cents: int) -> Transaction:
    """Transacción ``GASTO`` persistida con el Monto ``cents`` en centavos."""
    return Transaction(
        id=None,
        owner_id=owner_id,
        category_id=category_id,
        type=MovementType.GASTO,
        amount=Money.from_cents(cents),
        transaction_date=tx_date,
        description=None,
        created_at=None,
    )


def test_generated_cases_cover_requested_count_and_set_sizes():
    # Arrange
    sizes = [len(spec[4]) for spec in GENERATED_CASES]

    # Act
    count = len(GENERATED_CASES)

    # Assert
    assert count >= 100
    assert min(sizes) >= 0 and max(sizes) <= MAX_SET_SIZE


# Feature: budgetly-backend, Property 9: El Gasto_Acumulado crece exactamente en el Monto agregado
@pytest.mark.parametrize("spec", ALL_CASES, ids=ALL_IDS)
def test_adding_matching_expense_increases_spent_by_exactly_its_amount(spec: CaseSpec):
    # Arrange
    owner_id, category_id, month, year, set_specs, (extra_day, extra_cents) = spec
    budget = Budget(
        id=1,
        owner_id=owner_id,
        category_id=category_id,
        limit=Money.positive("100.00"),
        period=Period.create(month, year),
        created_at=None,
    )
    base_set = [
        _expense(owner_id, category_id, date(year, month, day), cents)
        for day, cents in set_specs
    ]
    extra = _expense(owner_id, category_id, date(year, month, extra_day), extra_cents)

    # Act
    spent_before = accumulate_spent(budget, base_set)
    spent_after = accumulate_spent(budget, base_set + [extra])

    # Assert
    assert spent_after == spent_before + extra.amount.amount
    assert spent_after - spent_before == Decimal(extra_cents).scaleb(-2)
    assert spent_before.as_tuple().exponent == -2
    assert spent_after.as_tuple().exponent == -2
