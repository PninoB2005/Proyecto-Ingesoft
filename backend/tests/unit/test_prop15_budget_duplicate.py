"""Property 15: detección de Presupuesto duplicado (Req 15.1).

Dos Presupuestos ocupan el mismo espacio si y solo si coinciden Propietario,
Categoría, mes y año; el Límite y el Identificador no influyen. La prueba
comprueba ``Budget.same_slot_as`` (incluida su simetría) y que
``find_duplicate`` devuelve el Presupuesto que comparte el espacio y nunca el
propio candidato ni otro Presupuesto con su mismo Identificador.

Sin biblioteca de PBT (DT14): 5 fronteras (todo igual salvo el Límite, o solo
un campo distinto) y 100 pares deterministas generados con ``random.Random``
de semilla fija, en los que cada campo difiere con probabilidad 1/2.
"""

import dataclasses
import random
from decimal import Decimal

import pytest

from app.domain.entities.budget import Budget
from app.domain.services.budget_uniqueness import find_duplicate
from app.domain.value_objects.money import Money
from app.domain.value_objects.period import Period

SEED = 20260415
GENERATED_CASE_COUNT = 100

# Rango de años del Período y cota del Límite, escritos aquí para no depender
# de las constantes del dominio.
MIN_YEAR = 2000
MAX_YEAR = 2100
MAX_CENTS = 99_999_999_999_999

CANDIDATE_ID = 1
OTHER_ID = 2

# Campos del espacio de un Presupuesto: (Propietario, Categoría, mes, año).
BASE_SLOT = (7, 3, 6, 2026)

# Cada frontera: (campos de a, campos de b, Límite de a, Límite de b).
BOUNDARY_CASES = (
    pytest.param(BASE_SLOT, BASE_SLOT, "0.01", "999999999999.99", id="solo-limite"),
    pytest.param(BASE_SLOT, (7, 3, 7, 2026), "10.00", "10.00", id="solo-mes"),
    pytest.param(BASE_SLOT, (7, 3, 6, 2027), "10.00", "10.00", id="solo-anio"),
    pytest.param(BASE_SLOT, (7, 4, 6, 2026), "10.00", "10.00", id="solo-categoria"),
    pytest.param(BASE_SLOT, (8, 3, 6, 2026), "10.00", "10.00", id="solo-propietario"),
)


def _different(rng: random.Random, value: int, low: int, high: int) -> int:
    """Devuelve un entero de ``low`` a ``high`` distinto de ``value``."""
    other = rng.randint(low, high - 1)
    return other + 1 if other >= value else other


def _random_limit(rng: random.Random) -> str:
    """Devuelve un Límite válido al azar como texto con 2 decimales."""
    return str(Decimal(rng.randint(1, MAX_CENTS)).scaleb(-2))


def _generate_cases() -> list:
    """Genera pares de espacios en los que cada campo difiere con probabilidad 1/2."""
    rng = random.Random(SEED)
    ranges = ((1, 1000), (1, 1000), (1, 12), (MIN_YEAR, MAX_YEAR))
    cases = []
    for index in range(GENERATED_CASE_COUNT):
        slot_a = tuple(rng.randint(low, high) for low, high in ranges)
        slot_b = tuple(
            _different(rng, value, low, high) if rng.random() < 0.5 else value
            for value, (low, high) in zip(slot_a, ranges)
        )
        cases.append(
            pytest.param(
                slot_a,
                slot_b,
                _random_limit(rng),
                _random_limit(rng),
                id=f"generado-{index}",
            )
        )
    return cases


ALL_CASES = (*BOUNDARY_CASES, *_generate_cases())


def _budget(budget_id: int, slot: tuple, limit_text: str) -> Budget:
    """Crea un Presupuesto persistido con el espacio y el Límite indicados."""
    owner_id, category_id, month, year = slot
    return Budget(
        id=budget_id,
        owner_id=owner_id,
        category_id=category_id,
        limit=Money.positive(Decimal(limit_text)),
        period=Period.create(month, year),
        created_at=None,
    )


def test_generated_cases_cover_both_outcomes_and_every_field() -> None:
    # Arrange
    generated = [case.values for case in ALL_CASES[len(BOUNDARY_CASES):]]

    # Act
    same = [slot_a == slot_b for slot_a, slot_b, _, _ in generated]
    differing_fields = {
        position
        for slot_a, slot_b, _, _ in generated
        for position in range(4)
        if slot_a[position] != slot_b[position]
    }

    # Assert
    assert len(generated) >= 100
    assert any(same) and not all(same)
    assert differing_fields == {0, 1, 2, 3}


# Feature: budgetly-backend, Property 15: Detección de Presupuesto duplicado
# For any par de Presupuestos, same_slot_as SHALL ser verdadero si y solo si
# ambos comparten Propietario, Categoría, mes y año.
# **Validates: Requirements 15.1**
@pytest.mark.parametrize(("slot_a", "slot_b", "limit_a", "limit_b"), ALL_CASES)
def test_same_slot_as_is_true_only_when_owner_category_month_and_year_match(
    slot_a: tuple, slot_b: tuple, limit_a: str, limit_b: str
) -> None:
    # Arrange
    budget_a = _budget(CANDIDATE_ID, slot_a, limit_a)
    budget_b = _budget(OTHER_ID, slot_b, limit_b)
    expected = slot_a == slot_b

    # Act
    a_vs_b = budget_a.same_slot_as(budget_b)
    b_vs_a = budget_b.same_slot_as(budget_a)

    # Assert
    assert a_vs_b is expected
    assert b_vs_a is expected


# Feature: budgetly-backend, Property 15: Detección de Presupuesto duplicado
# find_duplicate devuelve el Presupuesto que comparte el espacio y tiene otro
# Identificador, y None en otro caso.
# **Validates: Requirements 15.1**
@pytest.mark.parametrize(("slot_a", "slot_b", "limit_a", "limit_b"), ALL_CASES)
def test_find_duplicate_returns_other_budget_only_when_slot_matches(
    slot_a: tuple, slot_b: tuple, limit_a: str, limit_b: str
) -> None:
    # Arrange
    candidate = _budget(CANDIDATE_ID, slot_a, limit_a)
    other = _budget(OTHER_ID, slot_b, limit_b)
    expected = other if slot_a == slot_b else None

    # Act
    result = find_duplicate(candidate, [other])

    # Assert
    assert result is expected


# Feature: budgetly-backend, Property 15: Detección de Presupuesto duplicado
# find_duplicate nunca devuelve el propio candidato ni un Presupuesto con su
# mismo Identificador, aunque compartan el espacio.
# **Validates: Requirements 15.1**
@pytest.mark.parametrize(("slot_a", "slot_b", "limit_a", "limit_b"), ALL_CASES)
def test_find_duplicate_never_returns_budget_with_candidate_id(
    slot_a: tuple, slot_b: tuple, limit_a: str, limit_b: str
) -> None:
    # Arrange
    candidate = _budget(CANDIDATE_ID, slot_a, limit_a)
    same_id_copy = dataclasses.replace(candidate, limit=Money.positive(Decimal(limit_b)))
    other = _budget(OTHER_ID, slot_b, limit_b)
    expected = other if slot_a == slot_b else None

    # Act
    only_self = find_duplicate(candidate, [candidate, same_id_copy])
    with_other = find_duplicate(candidate, [candidate, same_id_copy, other])

    # Assert
    assert only_self is None
    assert with_other is expected
