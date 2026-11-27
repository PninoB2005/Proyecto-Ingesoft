"""Property 8: el Balance es aditivo sobre uniones disjuntas (Req 17.4).

Para cualquier par de conjuntos disjuntos de Transacciones ``A`` y ``B``,
``compute_balance(A ∪ B)`` es igual a ``compute_balance(A) +
compute_balance(B)``. La prueba construye una lista de Transacciones con
Identificadores distintos, tipos mezclados y Montos aleatorios, la reparte al
azar en ``A`` y ``B`` (cada elemento va a exactamente un lado) y comprueba la
igualdad. También comprueba que la partición es válida: los Identificadores de
``A`` y ``B`` son disjuntos y su unión es la del conjunto original.

Sin biblioteca de PBT (DT14): una sola prueba parametrizada con las fronteras
(``A`` vacío, ``B`` vacío, ambos vacíos) y con 100 particiones deterministas
generadas con ``random.Random`` de semilla fija.
"""

import random
from datetime import date, datetime
from decimal import Decimal

import pytest

from app.domain.entities.transaction import Transaction
from app.domain.services.balance import compute_balance
from app.domain.value_objects.enums import MovementType
from app.domain.value_objects.money import Money

SEED = 20260408
GENERATED_CASE_COUNT = 100
MAX_TRANSACTIONS = 30
MAX_CENTS = 99_999_999_999_999  # Money.MAX en centavos.
OWNER_ID = 1
TRANSACTION_DATE = date(2025, 6, 15)
CREATED_AT = datetime(2025, 6, 15, 12, 0, 0)


def _make_transaction(
    transaction_id: int, movement_type: MovementType, cents: int
) -> Transaction:
    """Crea una Transacción persistida con el Identificador y el Monto dados."""
    return Transaction(
        id=transaction_id,
        owner_id=OWNER_ID,
        category_id=1 if movement_type == MovementType.INGRESO else 2,
        type=movement_type,
        amount=Money.positive(Decimal(cents).scaleb(-2)),
        transaction_date=TRANSACTION_DATE,
        description=None,
        created_at=CREATED_AT,
    )


def _random_cents(rng: random.Random) -> int:
    """Devuelve centavos positivos: casi siempre pequeños, a veces cerca de MAX."""
    if rng.random() < 0.1:
        return rng.randint(MAX_CENTS // 2, MAX_CENTS)
    return rng.randint(1, 10_000_000)


def _random_transactions(rng: random.Random, count: int) -> list[Transaction]:
    """Genera ``count`` Transacciones con Identificadores distintos y tipos mezclados."""
    ids = rng.sample(range(1, 1_000_000), count)
    return [
        _make_transaction(
            transaction_id,
            rng.choice((MovementType.INGRESO, MovementType.GASTO)),
            _random_cents(rng),
        )
        for transaction_id in ids
    ]


def _partition(
    rng: random.Random, transactions: list[Transaction]
) -> tuple[list[Transaction], list[Transaction]]:
    """Reparte cada Transacción en exactamente uno de dos lados al azar."""
    side_a: list[Transaction] = []
    side_b: list[Transaction] = []
    for transaction in transactions:
        (side_a if rng.random() < 0.5 else side_b).append(transaction)
    return side_a, side_b


def _boundary_cases() -> list:
    """Fronteras: ``A`` vacío, ``B`` vacío y ambos vacíos."""
    rng = random.Random(SEED - 1)
    only_b = _random_transactions(rng, 5)
    only_a = _random_transactions(rng, 5)
    return [
        pytest.param([], only_b, only_b, id="A-vacio"),
        pytest.param(only_a, [], only_a, id="B-vacio"),
        pytest.param([], [], [], id="ambos-vacios"),
    ]


def _generated_cases() -> list:
    """Genera particiones deterministas de listas aleatorias de Transacciones."""
    rng = random.Random(SEED)
    cases = []
    for index in range(GENERATED_CASE_COUNT):
        original = _random_transactions(rng, rng.randint(1, MAX_TRANSACTIONS))
        side_a, side_b = _partition(rng, original)
        cases.append(pytest.param(side_a, side_b, original, id=f"generado-{index:03d}"))
    return cases


# Feature: budgetly-backend, Property 8: For any par de conjuntos disjuntos de
# Transacciones A y B, compute_balance(A ∪ B) SHALL ser igual a
# compute_balance(A) + compute_balance(B).
@pytest.mark.parametrize(
    ("side_a", "side_b", "original"), _boundary_cases() + _generated_cases()
)
def test_balance_of_disjoint_union_equals_sum_of_balances(
    side_a: list[Transaction],
    side_b: list[Transaction],
    original: list[Transaction],
) -> None:
    # Arrange
    ids_a = {transaction.id for transaction in side_a}
    ids_b = {transaction.id for transaction in side_b}
    original_ids = {transaction.id for transaction in original}
    union = side_a + side_b

    # Act
    balance_union = compute_balance(union)
    balance_a = compute_balance(side_a)
    balance_b = compute_balance(side_b)

    # Assert
    assert ids_a.isdisjoint(ids_b)
    assert ids_a | ids_b == original_ids
    assert len(union) == len(original)
    assert balance_union == balance_a + balance_b
    assert balance_union == compute_balance(original)
    assert balance_union.as_tuple().exponent == -2


def test_balance_of_two_empty_sets_is_zero() -> None:
    # Arrange
    side_a: list[Transaction] = []
    side_b: list[Transaction] = []

    # Act
    balance = compute_balance(side_a + side_b)

    # Assert
    assert balance == Decimal("0.00")
    assert balance.as_tuple().exponent == -2
