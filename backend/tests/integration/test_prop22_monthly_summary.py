"""Property 22: consistencia del resumen mensual (Req 34.4, 34.5)."""

import random
from decimal import Decimal

import pytest

from tests.conftest import create_category

SEED = 1022
CASE_COUNT = 20
YEAR = 2025


def _cases():
    rng = random.Random(SEED)
    return [rng.getrandbits(32) for _ in range(CASE_COUNT)]


@pytest.mark.parametrize("seed", _cases())
def test_monthly_summary_matches_period_and_year_balance(
    client, user_headers, admin_headers, seed
):
    # Feature: budgetly-backend, Property 22: For any reparto de Transacciones en un año, cada mes de /dashboard/monthly-summary SHALL coincidir con /dashboard/summary de ese mes y la suma de los 12 Balances SHALL ser el Balance anual.
    # Arrange
    rng = random.Random(seed)
    gasto = create_category(client, admin_headers, "Comida", "GASTO")
    ingreso = create_category(client, admin_headers, "Salario", "INGRESO")
    expected_balance = Decimal("0.00")
    for _ in range(rng.randint(1, 12)):
        year = rng.choice([YEAR - 1, YEAR, YEAR + 1])
        month = rng.randint(1, 12)
        movement = rng.choice(["GASTO", "INGRESO"])
        amount = Decimal(f"{rng.randint(1, 500)}.{rng.randint(0, 99):02d}")
        client.post("/api/v1/transactions", headers=user_headers, json={
            "type": movement,
            "amount": str(amount),
            "category_id": gasto if movement == "GASTO" else ingreso,
            "transaction_date": f"{year}-{month:02d}-15",
            "description": None,
        })
        if year == YEAR:
            expected_balance += amount if movement == "INGRESO" else -amount

    # Act
    months = client.get(
        f"/api/v1/dashboard/monthly-summary?year={YEAR}", headers=user_headers
    ).json()

    # Assert
    total_balance = Decimal("0.00")
    for m in months:
        total_balance += Decimal(m["balance"])
        period = client.get(
            f"/api/v1/dashboard/summary?month={m['month']}&year={YEAR}",
            headers=user_headers,
        ).json()
        assert m["income"] == period["income"]
        assert m["expense"] == period["expense"]
        assert m["balance"] == period["balance"]
    assert total_balance == expected_balance
