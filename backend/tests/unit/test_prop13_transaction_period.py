"""Property 13: el Período depende solo del mes y el año de la fecha (Req 12.2, 12.3).

El Período de una Transacción es el mes de calendario de su
Fecha_de_Transacción: no depende del día ni de la Fecha_Actual (Req 12.3). Una
Transacción_Futura, con fecha posterior a la Fecha_Actual, se acepta y
pertenece al Período de su propia fecha (Req 12.2, D1). La prueba comprueba
que ``Transaction.create`` acepta cada fecha, que ``tx.period`` tiene el mes y
el año de la fecha, que ``tx.period.contains(fecha)`` es verdadero y que otra
fecha del mismo mes con un día distinto produce el mismo Período.

Sin biblioteca de PBT (DT14): una sola prueba parametrizada con las fronteras
de la tarea 3.5 y con 100 fechas deterministas del Rango_de_Fechas_Soportado
generadas con ``random.Random`` de semilla fija.
"""

import calendar
import random
from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.domain.entities.category import Category
from app.domain.entities.transaction import Transaction
from app.domain.value_objects.category_name import CategoryName
from app.domain.value_objects.enums import MovementType
from app.domain.value_objects.money import Money
from app.domain.value_objects.transaction_date import MAX_DATE, MIN_DATE

SEED = 20260413
GENERATED_CASE_COUNT = 100
FUTURE_OFFSET_DAYS = 30

# Fecha posterior a la Fecha_Actual dentro del Rango_de_Fechas_Soportado:
# una Transacción_Futura (Req 12.2, D1).
FUTURE_DATE = min(date.today() + timedelta(days=FUTURE_OFFSET_DAYS), MAX_DATE)

# Fronteras de la tarea 3.5 como (id, fecha).
BOUNDARY_DATES = (
    ("minima-2000-01-01", date(2000, 1, 1)),
    ("maxima-2100-12-31", date(2100, 12, 31)),
    ("bisiesto-2024-02-29", date(2024, 2, 29)),
    ("ultimo-dia-de-mes-2023-04-30", date(2023, 4, 30)),
    ("futura", FUTURE_DATE),
)


def _other_day_same_month(rng: random.Random, d: date) -> date:
    """Devuelve una fecha del mismo mes y año que ``d`` con un día distinto."""
    _, days_in_month = calendar.monthrange(d.year, d.month)
    other_days = [day for day in range(1, days_in_month + 1) if day != d.day]
    return d.replace(day=rng.choice(other_days))


def _generate_dates(rng: random.Random, count: int) -> list[date]:
    """Genera ``count`` fechas uniformes del Rango_de_Fechas_Soportado."""
    low, high = MIN_DATE.toordinal(), MAX_DATE.toordinal()
    return [date.fromordinal(rng.randint(low, high)) for _ in range(count)]


def _build_cases(seed: int, count: int) -> list:
    """Arma los casos (fecha, otra fecha del mismo mes) de fronteras y generados."""
    rng = random.Random(seed)
    cases = [
        pytest.param(d, _other_day_same_month(rng, d), id=f"frontera-{case_id}")
        for case_id, d in BOUNDARY_DATES
    ]
    cases += [
        pytest.param(
            d,
            _other_day_same_month(rng, d),
            id=f"generado-{index:03d}-{d.isoformat()}",
        )
        for index, d in enumerate(_generate_dates(rng, count))
    ]
    return cases


PERIOD_CASES = _build_cases(SEED, GENERATED_CASE_COUNT)


def _expense_category() -> Category:
    """Categoría de gasto persistida y activa para crear Transacciones."""
    return Category(
        id=1,
        name=CategoryName.create("Comida"),
        type=MovementType.GASTO,
        description=None,
        is_active=True,
    )


def _create_transaction(category: Category, transaction_date: date) -> Transaction:
    """Crea una Transacción de gasto válida con la fecha indicada."""
    return Transaction.create(
        owner_id=1,
        category=category,
        type=MovementType.GASTO,
        amount=Money.positive(Decimal("10.00")),
        transaction_date=transaction_date,
        description=None,
    )


def test_future_boundary_date_is_after_today() -> None:
    """La frontera futura es posterior a la Fecha_Actual (Transacción_Futura)."""
    # Arrange
    today = date.today()

    # Act
    is_future = FUTURE_DATE > today

    # Assert
    assert is_future


# Feature: budgetly-backend, Property 13: El Período depende solo del mes y el
# año de la Fecha_de_Transacción
# For any Fecha_de_Transacción dentro del Rango_de_Fechas_Soportado, incluidas
# las Transacciones_Futuras, el Período asignado SHALL tener el mes y el año de
# esa fecha, sin depender de la Fecha_Actual ni del día.
# **Validates: Requirements 12.2, 12.3**
@pytest.mark.parametrize(("transaction_date", "same_month_date"), PERIOD_CASES)
def test_transaction_period_has_month_and_year_of_its_date_regardless_of_day(
    transaction_date: date, same_month_date: date
) -> None:
    """El Período de la Transacción es el mes y el año de su fecha, sin el día."""
    # Arrange
    category = _expense_category()

    # Act
    tx = _create_transaction(category, transaction_date)
    same_month_tx = _create_transaction(category, same_month_date)

    # Assert
    assert tx.transaction_date == transaction_date
    assert (tx.period.month, tx.period.year) == (
        transaction_date.month,
        transaction_date.year,
    )
    assert tx.period.contains(transaction_date)
    assert same_month_date.day != transaction_date.day
    assert same_month_tx.period == tx.period
