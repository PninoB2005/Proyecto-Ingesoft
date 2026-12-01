"""Property 23: estado del Presupuesto consistente entre endpoints (Req 35.3)."""

import random

import pytest

from tests.conftest import create_category

SEED = 1023
CASE_COUNT = 25


def _cases():
    rng = random.Random(SEED)
    return [rng.getrandbits(32) for _ in range(CASE_COUNT)]


@pytest.mark.parametrize("seed", _cases())
def test_budget_status_matches_single_budget(client, user_headers, admin_headers, seed):
    # Feature: budgetly-backend, Property 23: For any Presupuesto del Usuario_Autenticado, spent, percentage y status de /dashboard/budget-status SHALL coincidir con GET /api/v1/budgets/{id}.
    # Arrange
    rng = random.Random(seed)
    cats = [
        create_category(client, admin_headers, f"Cat{i}", "GASTO")
        for i in range(rng.randint(1, 3))
    ]
    for cat in cats:
        limit = f"{rng.randint(50, 500)}.00"
        client.post("/api/v1/budgets", headers=user_headers, json={
            "category_id": cat, "limit": limit, "month": 6, "year": 2025})
    for _ in range(rng.randint(0, 8)):
        amount = f"{rng.randint(1, 200)}.{rng.randint(0, 99):02d}"
        client.post("/api/v1/transactions", headers=user_headers, json={
            "type": "GASTO", "amount": amount, "category_id": rng.choice(cats),
            "transaction_date": "2025-06-15", "description": None})

    # Act
    status_list = client.get(
        "/api/v1/dashboard/budget-status?month=6&year=2025", headers=user_headers
    ).json()

    # Assert
    for item in status_list:
        single = client.get(
            f"/api/v1/budgets/{item['budget_id']}", headers=user_headers
        ).json()
        assert item["spent"] == single["spent"]
        assert item["percentage"] == single["percentage"]
        assert item["status"] == single["status"]
