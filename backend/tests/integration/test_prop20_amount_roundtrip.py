"""Property 20: round trip del Monto a través de la API (Req 26.8, 26.9, 26.10)."""

import random
from decimal import Decimal

import pytest

from tests.conftest import create_category

SEED = 1020
CASE_COUNT = 40
BOUNDARIES = ["0.01", "1", "10.5", "999999999999.99", "25.30"]


def _random_amount(rng: random.Random) -> str:
    units = rng.randint(0, 999999999999)
    cents = rng.randint(0, 99)
    return f"{units}.{cents:02d}"


def _cases():
    rng = random.Random(SEED)
    cases = list(BOUNDARIES)
    cases += [_random_amount(rng) for _ in range(CASE_COUNT)]
    return cases


@pytest.mark.parametrize("amount", _cases())
def test_amount_roundtrips_through_api(client, user_headers, admin_headers, amount):
    # Feature: budgetly-backend, Property 20: For any Monto válido enviado a POST /api/v1/transactions, la consulta posterior SHALL devolver un Monto numéricamente igual con 2 decimales.
    # Arrange
    cat = create_category(client, admin_headers, "Comida", "GASTO")
    as_number = hash(amount) % 2 == 0

    # Act
    if as_number:
        body = (
            '{"type":"GASTO","amount":%s,"category_id":%d,'
            '"transaction_date":"2025-06-15","description":null}' % (amount, cat)
        )
        created = client.post(
            "/api/v1/transactions",
            headers={**user_headers, "Content-Type": "application/json"},
            content=body,
        )
    else:
        created = client.post(
            "/api/v1/transactions",
            headers=user_headers,
            json={
                "type": "GASTO",
                "amount": amount,
                "category_id": cat,
                "transaction_date": "2025-06-15",
                "description": None,
            },
        )
    tx_id = created.json()["id"]
    fetched = client.get(f"/api/v1/transactions/{tx_id}", headers=user_headers).json()

    # Assert
    returned = fetched["amount"]
    assert isinstance(returned, str)
    assert Decimal(returned) == Decimal(amount).quantize(Decimal("0.01"))
    assert returned == f"{Decimal(returned):.2f}"
