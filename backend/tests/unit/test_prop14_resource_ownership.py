"""Property 14: la propiedad de un recurso equivale a la coincidencia del Identificador (Req 13.2).

Un Usuario es Propietario de una Transacción o de un Presupuesto si y solo si
su Identificador es igual al Identificador del Propietario registrado en el
recurso. La prueba comprueba que ``Transaction.is_owned_by(user.id)`` y
``Budget.is_owned_by(user.id)`` devuelven ``True`` cuando ambos
Identificadores coinciden y ``False`` cuando difieren.

Sin biblioteca de PBT (DT14): 6 pares frontera (``1``, ``2**63 - 1`` e
Identificadores consecutivos) y 100 pares deterministas generados con
``random.Random`` de semilla fija, la mitad iguales y la otra mitad distintos.
"""

import random
from datetime import date
from decimal import Decimal

import pytest

from app.domain.entities.budget import Budget
from app.domain.entities.category import Category
from app.domain.entities.transaction import Transaction
from app.domain.entities.user import User
from app.domain.value_objects.category_name import CategoryName
from app.domain.value_objects.email import Email
from app.domain.value_objects.enums import MovementType, Role
from app.domain.value_objects.money import Money
from app.domain.value_objects.period import Period

SEED = 20260414
GENERATED_CASE_COUNT = 100

# Rango de Identificadores (enteros positivos de 64 bits con signo).
MIN_ID = 1
MAX_ID = 2**63 - 1
# Cota de los Identificadores "pequeños", para mezclar valores habituales y
# valores cercanos al máximo.
SMALL_ID_MAX = 1_000

# Pares (Identificador del Usuario, Identificador del Propietario).
BOUNDARY_CASES = (
    (MIN_ID, MIN_ID),
    (MAX_ID, MAX_ID),
    (1, 2),
    (2, 1),
    (MAX_ID - 1, MAX_ID),
    (MAX_ID, MAX_ID - 1),
)

GASTO_CATEGORY = Category(
    id=1,
    name=CategoryName.create("Comida"),
    type=MovementType.GASTO,
    description=None,
    is_active=True,
)


def _random_id(rng: random.Random) -> int:
    """Genera un Identificador al azar: pequeño, cercano al máximo o cualquiera."""
    kind = rng.randrange(3)
    if kind == 0:
        return rng.randint(MIN_ID, SMALL_ID_MAX)
    if kind == 1:
        return rng.randint(MAX_ID - SMALL_ID_MAX, MAX_ID)
    return rng.randint(MIN_ID, MAX_ID)


def _different_id(rng: random.Random, other: int) -> int:
    """Genera un Identificador distinto de ``other``.

    A veces devuelve un vecino consecutivo de ``other`` para cubrir
    diferencias mínimas; si no, repite hasta obtener un valor distinto.
    """
    if rng.randrange(4) == 0:
        return other + 1 if other < MAX_ID else other - 1
    candidate = _random_id(rng)
    while candidate == other:
        candidate = _random_id(rng)
    return candidate


def _generate_cases(seed: int, count: int) -> list[tuple[int, int]]:
    """Genera ``count`` pares (Usuario, Propietario): pares iguales en índices pares."""
    rng = random.Random(seed)
    cases = []
    for index in range(count):
        owner_id = _random_id(rng)
        user_id = owner_id if index % 2 == 0 else _different_id(rng, owner_id)
        cases.append((user_id, owner_id))
    return cases


GENERATED_CASES = _generate_cases(SEED, GENERATED_CASE_COUNT)


def _case_id(prefix: str, user_id: int, owner_id: int) -> str:
    """Identificador legible de un caso: origen y si los Identificadores coinciden."""
    relation = "iguales" if user_id == owner_id else "distintos"
    return f"{prefix}-{relation}"


OWNERSHIP_CASES = [
    *(
        pytest.param(*case, id=_case_id(f"frontera-{index}", *case))
        for index, case in enumerate(BOUNDARY_CASES)
    ),
    *(
        pytest.param(*case, id=_case_id(f"generado-{index:03d}", *case))
        for index, case in enumerate(GENERATED_CASES)
    ),
]


def _user(user_id: int) -> User:
    """Crea un Usuario activo y persistido con el Identificador indicado."""
    return User(
        id=user_id,
        name="Usuario de prueba",
        email=Email.create("usuario@example.com"),
        password_hash="hash",
        role=Role.USER,
        is_active=True,
        created_at=None,
    )


def _transaction(owner_id: int) -> Transaction:
    """Crea una Transacción válida del Propietario indicado."""
    return Transaction.create(
        owner_id=owner_id,
        category=GASTO_CATEGORY,
        type=MovementType.GASTO,
        amount=Money.positive(Decimal("10.00")),
        transaction_date=date(2026, 4, 14),
        description=None,
    )


def _budget(owner_id: int) -> Budget:
    """Crea un Presupuesto válido del Propietario indicado."""
    return Budget.create(
        owner_id=owner_id,
        category=GASTO_CATEGORY,
        limit=Money.positive(Decimal("500.00")),
        period=Period.create(4, 2026),
    )


def test_generated_cases_are_half_equal_and_half_different() -> None:
    """Los pares generados son 50 iguales y 50 distintos, todos en rango."""
    # Arrange
    cases = GENERATED_CASES

    # Act
    equal_count = sum(1 for user_id, owner_id in cases if user_id == owner_id)
    in_range = all(MIN_ID <= v <= MAX_ID for case in cases for v in case)

    # Assert
    assert len(cases) == GENERATED_CASE_COUNT
    assert equal_count == GENERATED_CASE_COUNT // 2
    assert in_range is True


# Feature: budgetly-backend, Property 14: La propiedad de un recurso equivale a
# la coincidencia del Identificador
# For any Usuario y cualquier Transacción o Presupuesto, el Dominio SHALL
# considerar al Usuario Propietario del recurso si y solo si el Identificador
# del Usuario es igual al Identificador del Propietario registrado en el recurso.
# **Validates: Requirements 13.2**
@pytest.mark.parametrize(("user_id", "owner_id"), OWNERSHIP_CASES)
def test_transaction_is_owned_by_iff_identifiers_match(
    user_id: int, owner_id: int
) -> None:
    """``Transaction.is_owned_by(user.id)`` es verdadero solo si los Identificadores coinciden."""
    # Arrange
    user = _user(user_id)
    transaction = _transaction(owner_id)
    expected = user_id == owner_id

    # Act
    result = transaction.is_owned_by(user.id)

    # Assert
    assert result is expected
    assert transaction.owner_id == owner_id


# Feature: budgetly-backend, Property 14: La propiedad de un recurso equivale a
# la coincidencia del Identificador
# **Validates: Requirements 13.2**
@pytest.mark.parametrize(("user_id", "owner_id"), OWNERSHIP_CASES)
def test_budget_is_owned_by_iff_identifiers_match(
    user_id: int, owner_id: int
) -> None:
    """``Budget.is_owned_by(user.id)`` es verdadero solo si los Identificadores coinciden."""
    # Arrange
    user = _user(user_id)
    budget = _budget(owner_id)
    expected = user_id == owner_id

    # Act
    result = budget.is_owned_by(user.id)

    # Assert
    assert result is expected
    assert budget.owner_id == owner_id
