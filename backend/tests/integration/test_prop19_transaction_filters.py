"""Property 19: los filtros producen un subconjunto ordenado (Req 27.6, 27.7)."""

import random
from datetime import date

import pytest

from tests.conftest import create_category

SEED = 1019
CASE_COUNT = 30


def _cases():
    rng = random.Random(SEED)
    return [rng.getrandbits(32) for _ in range(CASE_COUNT)]


@pytest.mark.parametrize("seed", _cases())
def test_filtered_list_is_ordered_subset(client, user_headers, admin_headers, seed):
    # Feature: budgetly-backend, Property 19: For any combinación de filtros, la lista filtrada SHALL ser el subconjunto de la lista sin filtros que cumple todos los filtros, en el mismo orden.
    # Arrange
    rng = random.Random(seed)
    gasto1 = create_category(client, admin_headers, "Comida", "GASTO")
    gasto2 = create_category(client, admin_headers, "Transporte", "GASTO")
    ingreso1 = create_category(client, admin_headers, "Salario", "INGRESO")
    ingreso2 = create_category(client, admin_headers, "Extra", "INGRESO")
    cats = {"GASTO": [gasto1, gasto2], "INGRESO": [ingreso1, ingreso2]}
    for _ in range(rng.randint(1, 12)):
        movement = rng.choice(["GASTO", "INGRESO"])
        category_id = rng.choice(cats[movement])
        d = date(rng.randint(2024, 2026), rng.randint(1, 12), rng.randint(1, 28))
        client.post(
            "/api/v1/transactions",
            headers=user_headers,
            json={
                "type": movement,
                "amount": "1.00",
                "category_id": category_id,
                "transaction_date": d.isoformat(),
                "description": None,
            },
        )

    params = {}
    if rng.random() < 0.5:
        params["type"] = rng.choice(["GASTO", "INGRESO"])
    if rng.random() < 0.5:
        params["category_id"] = rng.choice([gasto1, gasto2, ingreso1, ingreso2])
    if rng.random() < 0.5:
        a = date(rng.randint(2024, 2026), rng.randint(1, 12), rng.randint(1, 28))
        b = date(rng.randint(2024, 2026), rng.randint(1, 12), rng.randint(1, 28))
        params["start_date"], params["end_date"] = sorted([a.isoformat(), b.isoformat()])

    # Act
    all_items = client.get("/api/v1/transactions", headers=user_headers).json()
    filtered = client.get(
        "/api/v1/transactions", headers=user_headers, params=params
    ).json()

    # Assert
    def matches(item):
        if "type" in params and item["type"] != params["type"]:
            return False
        if "category_id" in params and item["category_id"] != params["category_id"]:
            return False
        if "start_date" in params and item["transaction_date"] < params["start_date"]:
            return False
        if "end_date" in params and item["transaction_date"] > params["end_date"]:
            return False
        return True

    expected = [item for item in all_items if matches(item)]
    assert [i["id"] for i in filtered] == [i["id"] for i in expected]
