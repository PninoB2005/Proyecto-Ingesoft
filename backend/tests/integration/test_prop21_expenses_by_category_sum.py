"""Property 21: los gastos por Categoría suman el total del resumen (Req 33.5)."""

import random
from decimal import Decimal

import pytest

from tests.conftest import create_category, register_and_login

SEED = 1021
CASE_COUNT = 25


def _cases():
    rng = random.Random(SEED)
    return [rng.getrandbits(32) for _ in range(CASE_COUNT)]


@pytest.mark.parametrize("seed", _cases())
def test_expenses_sum_equals_summary_expense(client, user_headers, admin_headers, seed):
    # Feature: budgetly-backend, Property 21: For any conjunto de GASTO del Período, la suma de los total de /dashboard/expenses-by-category SHALL ser igual al total de gastos de /dashboard/summary.
    # Arrange
    rng = random.Random(seed)
    cats = [
        create_category(client, admin_headers, f"Cat{i}", "GASTO")
        for i in range(rng.randint(1, 4))
    ]
    income = create_category(client, admin_headers, "Salario", "INGRESO")
    other = register_and_login(client, email="otro@example.com")

    for _ in range(rng.randint(1, 10)):
        amount = f"{rng.randint(1, 999)}.{rng.randint(0, 99):02d}"
        client.post(
            "/api/v1/transactions",
            headers=user_headers,
            json={
                "type": "GASTO",
                "amount": amount,
                "category_id": rng.choice(cats),
                "transaction_date": "2025-06-15",
                "description": None,
            },
        )
    # Ruido: ingreso, otro mes y otro usuario, no deben contar.
    client.post("/api/v1/transactions", headers=user_headers, json={
        "type": "INGRESO", "amount": "500.00", "category_id": income,
        "transaction_date": "2025-06-15", "description": None})
    client.post("/api/v1/transactions", headers=user_headers, json={
        "type": "GASTO", "amount": "77.00", "category_id": cats[0],
        "transaction_date": "2025-05-15", "description": None})
    client.post("/api/v1/transactions", headers=other, json={
        "type": "GASTO", "amount": "88.00", "category_id": cats[0],
        "transaction_date": "2025-06-15", "description": None})

    # Act
    expenses = client.get(
        "/api/v1/dashboard/expenses-by-category?month=6&year=2025", headers=user_headers
    ).json()
    summary = client.get(
        "/api/v1/dashboard/summary?month=6&year=2025", headers=user_headers
    ).json()

    # Assert
    total = sum((Decimal(e["total"]) for e in expenses), Decimal("0.00"))
    assert total == Decimal(summary["expense"])
