"""Property 18: orden del listado de Transacciones (Req 26.5)."""

import random
from datetime import date

import pytest

from tests.conftest import create_category

SEED = 1018
CASE_COUNT = 30
DATES = [date(2000, 1, 1), date(2100, 12, 31), date(2026, 1, 1), date(2025, 6, 15)]


def _random_date(rng: random.Random) -> str:
    choices = DATES + [
        date(rng.randint(2000, 2100), rng.randint(1, 12), rng.randint(1, 28))
    ]
    return rng.choice(choices).isoformat()


def _cases():
    rng = random.Random(SEED)
    cases = []
    for _ in range(CASE_COUNT):
        count = rng.randint(1, 12)
        cases.append([_random_date(rng) for _ in range(count)])
    return cases


@pytest.mark.parametrize("dates", _cases())
def test_list_is_ordered_by_date_then_id_desc(
    client, user_headers, admin_headers, dates
):
    # Feature: budgetly-backend, Property 18: For any conjunto de Transacciones de un Usuario_Autenticado, GET /api/v1/transactions SHALL devolverlas ordenadas por Fecha_de_Transacción descendente y, a igual Fecha_de_Transacción, por Identificador descendente.
    # Arrange
    cat = create_category(client, admin_headers, "Comida", "GASTO")
    for d in dates:
        client.post(
            "/api/v1/transactions",
            headers=user_headers,
            json={
                "type": "GASTO",
                "amount": "1.00",
                "category_id": cat,
                "transaction_date": d,
                "description": None,
            },
        )

    # Act
    items = client.get("/api/v1/transactions", headers=user_headers).json()

    # Assert
    keys = [(item["transaction_date"], item["id"]) for item in items]
    assert keys == sorted(keys, key=lambda k: (k[0], k[1]), reverse=True)
