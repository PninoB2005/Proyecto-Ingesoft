"""Property 7: el Balance es la suma firmada e independiente del orden (Req 17).

``compute_balance`` debe producir la suma de los Montos ``INGRESO`` menos la
suma de los Montos ``GASTO`` con aritmética ``Decimal`` (Req 17.1), ``0.00``
para el conjunto vacío (Req 17.2), un valor negativo cuando los gastos superan
a los ingresos (Req 17.3) y el mismo valor para cualquier permutación del
conjunto (Req 17.5).

El valor esperado se calcula en la prueba de forma independiente: suma de
centavos enteros convertida a ``Decimal`` con exponente -2.

Sin biblioteca de PBT (DT14): una prueba parametrizada con las fronteras y con
100 conjuntos de 0 a 30 Transacciones generados con ``random.Random`` de
semilla fija.
"""

import random
from datetime import date
from decimal import Decimal

import pytest

from app.domain.entities.transaction import Transaction
from app.domain.services.balance import compute_balance
from app.domain.value_objects.enums import MovementType
from app.domain.value_objects.money import Money

SEED = 20260417
GENERATED_CASE_COUNT = 100
MAX_TRANSACTIONS = 30
OWNER_ID = 7
INCOME_CATEGORY_ID = 1
EXPENSE_CATEGORY_ID = 2
TX_DATE = date(2026, 4, 17)
# Cota por Monto para que 30 Montos sumados no superen Money.MAX.
MAX_CENTS = int(Money.MAX * 100) // MAX_TRANSACTIONS
SMALL_MAX_CENTS = 100_000_00

INGRESO = MovementType.INGRESO
GASTO = MovementType.GASTO

# Fronteras como (id, [(tipo, centavos)], balance esperado concreto).
BOUNDARY_CASES = (
    ("conjunto-vacio", [], Decimal("0.00")),
    ("solo-ingreso", [(INGRESO, 150050), (INGRESO, 1)], Decimal("1500.51")),
    ("solo-gasto", [(GASTO, 2500), (GASTO, 99)], Decimal("-25.99")),
    (
        "gastos-mayores-que-ingresos",
        [(INGRESO, 10000), (GASTO, 7550), (GASTO, 5000)],
        Decimal("-25.50"),
    ),
)


def _random_cents(rng: random.Random) -> int:
    """Devuelve centavos positivos: casi siempre pequeños y a veces grandes."""
    if rng.random() < 0.1:
        return rng.randint(1, MAX_CENTS)
    return rng.randint(1, SMALL_MAX_CENTS)


def _generate_specs(rng: random.Random) -> list[tuple[MovementType, int]]:
    """Genera de 0 a 30 pares (tipo, centavos) con tipos al azar."""
    size = rng.randint(0, MAX_TRANSACTIONS)
    return [(rng.choice((INGRESO, GASTO)), _random_cents(rng)) for _ in range(size)]


def _expected_balance(specs: list[tuple[MovementType, int]]) -> Decimal:
    """Calcula el Balance esperado con centavos enteros, sin el servicio."""
    income = sum(cents for kind, cents in specs if kind is INGRESO)
    expense = sum(cents for kind, cents in specs if kind is GASTO)
    return Decimal(income - expense).scaleb(-2)


def _build_transactions(specs: list[tuple[MovementType, int]]) -> list[Transaction]:
    """Construye Transacciones válidas con Identificadores distintos."""
    return [
        Transaction(
            id=index,
            owner_id=OWNER_ID,
            category_id=INCOME_CATEGORY_ID if kind is INGRESO else EXPENSE_CATEGORY_ID,
            type=kind,
            amount=Money.from_cents(cents),
            transaction_date=TX_DATE,
            description=None,
            created_at=None,
        )
        for index, (kind, cents) in enumerate(specs, start=1)
    ]


def _build_cases(seed: int, count: int) -> list:
    """Arma los casos (especificaciones, esperado, semilla de barajado)."""
    rng = random.Random(seed)
    cases = [
        pytest.param(specs, expected, rng.randrange(2**32), id=f"frontera-{case_id}")
        for case_id, specs, expected in BOUNDARY_CASES
    ]
    for index in range(count):
        specs = _generate_specs(rng)
        cases.append(
            pytest.param(
                specs,
                _expected_balance(specs),
                rng.randrange(2**32),
                id=f"generado-{index:03d}-n{len(specs)}",
            )
        )
    return cases


# Feature: budgetly-backend, Property 7: For any conjunto de Transacciones de un
# Usuario, compute_balance SHALL producir la suma de los Montos INGRESO menos la
# suma de los Montos GASTO con aritmética Decimal, SHALL producir 0.00 para el
# conjunto vacío y SHALL producir el mismo valor para cualquier permutación del
# conjunto.
@pytest.mark.parametrize(
    ("specs", "expected", "shuffle_seed"),
    _build_cases(SEED, GENERATED_CASE_COUNT),
)
def test_compute_balance_is_signed_sum_and_order_independent(
    specs: list[tuple[MovementType, int]],
    expected: Decimal,
    shuffle_seed: int,
) -> None:
    # Arrange
    transactions = _build_transactions(specs)
    shuffled = list(transactions)
    random.Random(shuffle_seed).shuffle(shuffled)

    # Act
    balance = compute_balance(transactions)
    shuffled_balance = compute_balance(shuffled)

    # Assert
    assert expected == _expected_balance(specs)
    assert isinstance(balance, Decimal)
    assert balance == expected
    assert balance.as_tuple().exponent == -2
    assert shuffled_balance == balance
    assert shuffled_balance.as_tuple().exponent == -2
