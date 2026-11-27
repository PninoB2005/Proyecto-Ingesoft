"""Property 11: estado del Presupuesto según umbrales exactos (Req 16.5 a 16.9, 45.7).

``evaluate_budget`` asigna exactamente un estado comparando el Gasto_Acumulado
``s`` con el Límite ``L`` en ``Decimal`` exacto, sin usar el
Porcentaje_Consumido redondeado: ``OK`` si ``s < 0.8·L``, ``WARNING``
(Advertencia_de_Presupuesto) si ``0.8·L ≤ s ≤ L`` y ``EXCEEDED``
(Alerta_de_Exceso) si ``s > L``.

Sin biblioteca de PBT (DT14): la prueba de fronteras usa Límites cuyo número
de centavos es múltiplo de 5, para que ``0.8·L`` tenga 2 decimales, y la
prueba generada usa pares (Límite, Gasto) deterministas obtenidos con
``random.Random`` de semilla fija. Los estados esperados se calculan con
enteros de centavos, sin ``float`` y sin usar el servicio evaluado.
"""

import random
from decimal import Decimal

import pytest

from app.domain.services.budget_evaluation import evaluate_budget
from app.domain.value_objects.enums import BudgetStatus
from app.domain.value_objects.money import Money

SEED = 20260411
GENERATED_CASES_PER_STATUS = 40
SEEDED_BOUNDARY_LIMIT_COUNT = 6
# Cota superior del Límite en centavos (999999999999.99).
MAX_CENTS = 99_999_999_999_999
# Dígitos de la cota en centavos, para sortear Límites de toda magnitud.
MAX_CENTS_DIGITS = 14

# Límites de frontera en centavos, todos múltiplos de 5: el menor posible
# (0.05), 1.00, 1.25, 100.00, 800.00 y la cota redondeada hacia abajo a un
# múltiplo de 5 centavos (999999999999.95).
FIXED_BOUNDARY_LIMITS = (5, 100, 125, 10_000, 80_000, 99_999_999_999_995)


def _cents_to_decimal(cents: int) -> Decimal:
    """Convierte un entero de centavos en un ``Decimal`` con 2 decimales."""
    return Decimal(cents).scaleb(-2)


def _random_limit_cents(rng: random.Random) -> int:
    """Sortea un Límite en centavos entre 1 y ``MAX_CENTS`` de magnitud variada.

    Primero se sortea el número de dígitos, porque un sorteo uniforme sobre
    todo el rango daría casi siempre Límites de 14 dígitos.
    """
    digits = rng.randint(1, MAX_CENTS_DIGITS)
    return rng.randint(10 ** (digits - 1), min(10**digits - 1, MAX_CENTS))


def _seeded_boundary_limits(seed: int, count: int) -> list[int]:
    """Genera ``count`` Límites distintos en centavos múltiplos de 5."""
    rng = random.Random(seed)
    seen = set(FIXED_BOUNDARY_LIMITS)
    limits: list[int] = []
    while len(limits) < count:
        cents = _random_limit_cents(rng) // 5 * 5
        if cents == 0 or cents in seen:
            continue
        seen.add(cents)
        limits.append(cents)
    return limits


BOUNDARY_LIMITS = (
    *FIXED_BOUNDARY_LIMITS,
    *_seeded_boundary_limits(SEED, SEEDED_BOUNDARY_LIMIT_COUNT),
)


def _boundary_cases(limits: tuple[int, ...]) -> list[tuple[int, int, BudgetStatus]]:
    """Devuelve los cuatro valores límite de cada Límite (Req 45.7).

    Con ``L`` en centavos múltiplo de 5, ``0.8·L`` es exactamente
    ``L * 4 // 5`` centavos; los Gastos son ``0.8·L − 0.01``, ``0.8·L``,
    ``L`` y ``L + 0.01``.
    """
    cases: list[tuple[int, int, BudgetStatus]] = []
    for limit_cents in limits:
        warning_cents = limit_cents * 4 // 5
        cases.extend(
            (
                (limit_cents, warning_cents - 1, BudgetStatus.OK),
                (limit_cents, warning_cents, BudgetStatus.WARNING),
                (limit_cents, limit_cents, BudgetStatus.WARNING),
                (limit_cents, limit_cents + 1, BudgetStatus.EXCEEDED),
            )
        )
    return cases


def _status_predicates(limit_cents: int, spent_cents: int) -> dict[BudgetStatus, bool]:
    """Evalúa con enteros de centavos los tres casos exactos de la Property 11."""
    return {
        BudgetStatus.OK: spent_cents * 100 < limit_cents * 80,
        BudgetStatus.WARNING: limit_cents * 80 <= spent_cents * 100
        and spent_cents <= limit_cents,
        BudgetStatus.EXCEEDED: spent_cents > limit_cents,
    }


def _generate_pairs(rng: random.Random, per_status: int) -> list[tuple[int, int]]:
    """Genera ``per_status`` pares (Límite, Gasto) en centavos por cada zona.

    Para un Límite ``L``, el menor Gasto con ``WARNING`` es ``ceil(4·L/5)``.
    La zona ``OK`` es ``[0, ceil(4·L/5) − 1]``, la zona ``WARNING`` es
    ``[ceil(4·L/5), L]`` y la zona ``EXCEEDED`` es ``[L + 1, 2·L + 1]``; las
    tres son no vacías para todo ``L ≥ 1``. El Gasto puede superar la cota
    del Monto, porque el Gasto_Acumulado es una suma de Montos.
    """
    pairs: list[tuple[int, int]] = []
    for _ in range(per_status):
        limit_cents = _random_limit_cents(rng)
        warning_start = -(-limit_cents * 4 // 5)
        pairs.append((limit_cents, rng.randint(0, warning_start - 1)))
        limit_cents = _random_limit_cents(rng)
        warning_start = -(-limit_cents * 4 // 5)
        pairs.append((limit_cents, rng.randint(warning_start, limit_cents)))
        limit_cents = _random_limit_cents(rng)
        pairs.append((limit_cents, rng.randint(limit_cents + 1, 2 * limit_cents + 1)))
    return pairs


BOUNDARY_CASES = _boundary_cases(BOUNDARY_LIMITS)
GENERATED_PAIRS = _generate_pairs(random.Random(SEED + 1), GENERATED_CASES_PER_STATUS)


# Feature: budgetly-backend, Property 11: Estado del Presupuesto según umbrales
# exactos. For any Límite L positivo y cualquier Gasto_Acumulado s,
# evaluate_budget SHALL asignar exactamente un estado: OK cuando s < 0.8·L,
# WARNING cuando 0.8·L ≤ s ≤ L y EXCEEDED cuando s > L, comparando con Decimal
# exacto y sin usar el Porcentaje_Consumido redondeado. Los casos de frontera
# 0.8·L − 0.01, 0.8·L, L y L + 0.01 SHALL clasificarse en ese orden como OK,
# WARNING, WARNING y EXCEEDED.
@pytest.mark.parametrize(
    ("limit_cents", "spent_cents", "expected_status"),
    [
        pytest.param(limit, spent, status, id=f"frontera-L{limit}-s{spent}")
        for limit, spent, status in BOUNDARY_CASES
    ],
)
def test_evaluate_budget_classifies_boundary_values_of_thresholds(
    limit_cents: int, spent_cents: int, expected_status: BudgetStatus
) -> None:
    # Arrange
    limit = Money.from_cents(limit_cents)
    spent = _cents_to_decimal(spent_cents)

    # Act
    evaluation = evaluate_budget(limit, spent)

    # Assert
    assert evaluation.status is expected_status


# Feature: budgetly-backend, Property 11: Estado del Presupuesto según umbrales
# exactos (pares generados con semilla fija).
@pytest.mark.parametrize(
    ("limit_cents", "spent_cents"),
    [
        pytest.param(limit, spent, id=f"generado-{index:03d}")
        for index, (limit, spent) in enumerate(GENERATED_PAIRS)
    ],
)
def test_evaluate_budget_status_matches_exactly_one_exact_predicate(
    limit_cents: int, spent_cents: int
) -> None:
    # Arrange
    limit = Money.from_cents(limit_cents)
    spent = _cents_to_decimal(spent_cents)
    predicates = _status_predicates(limit_cents, spent_cents)
    expected = [status for status, holds in predicates.items() if holds]

    # Act
    evaluation = evaluate_budget(limit, spent)

    # Assert
    assert len(expected) == 1
    assert evaluation.status is expected[0]


def test_generated_and_boundary_cases_cover_every_status() -> None:
    # Arrange
    generated_statuses = [
        next(s for s, holds in _status_predicates(lim, sp).items() if holds)
        for lim, sp in GENERATED_PAIRS
    ]
    boundary_statuses = [status for _, _, status in BOUNDARY_CASES]

    # Act
    generated_counts = {s: generated_statuses.count(s) for s in BudgetStatus}
    boundary_counts = {s: boundary_statuses.count(s) for s in BudgetStatus}

    # Assert
    assert len(GENERATED_PAIRS) >= 100
    assert len(BOUNDARY_LIMITS) >= 10
    assert all(count > 0 for count in generated_counts.values())
    assert all(count > 0 for count in boundary_counts.values())
    assert all(lim % 5 == 0 for lim in BOUNDARY_LIMITS)
