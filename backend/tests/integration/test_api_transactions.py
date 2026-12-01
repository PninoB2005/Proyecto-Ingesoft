"""Pruebas de la API de Transacciones (Req 11, 13, 26, 27, 28, 47.2)."""

import pytest

from tests.conftest import create_category, register_and_login


def _tx_body(category_id, **overrides):
    body = {
        "type": "GASTO",
        "amount": "25.30",
        "category_id": category_id,
        "transaction_date": "2025-06-15",
        "description": "Compra",
    }
    body.update(overrides)
    return body


def _create(client, headers, category_id, **overrides):
    return client.post(
        "/api/v1/transactions", headers=headers, json=_tx_body(category_id, **overrides)
    )


def test_create_returns_201_with_amount_as_string(client, user_headers, admin_headers):
    # Arrange
    cat = create_category(client, admin_headers, "Comida", "GASTO")

    # Act
    response = _create(client, user_headers, cat)

    # Assert
    assert response.status_code == 201
    data = response.json()
    assert data["id"] >= 1
    assert data["amount"] == "25.30"
    assert data["created_at"]


def test_create_accepts_amount_as_number(client, user_headers, admin_headers):
    # Arrange
    cat = create_category(client, admin_headers, "Comida", "GASTO")

    # Act: amount como número JSON escrito en el texto del cuerpo, sin pasar por float.
    response = client.post(
        "/api/v1/transactions",
        headers={**user_headers, "Content-Type": "application/json"},
        content=(
            '{"type":"GASTO","amount":25.30,"category_id":%d,'
            '"transaction_date":"2025-06-15","description":null}' % cat
        ),
    )

    # Assert
    assert response.status_code == 201
    assert response.json()["amount"] == "25.30"


def test_list_returns_200(client, user_headers, admin_headers):
    # Arrange
    cat = create_category(client, admin_headers, "Comida", "GASTO")
    _create(client, user_headers, cat)

    # Act
    response = client.get("/api/v1/transactions", headers=user_headers)

    # Assert
    assert response.status_code == 200
    assert len(response.json()) == 1


def test_get_and_update_and_delete(client, user_headers, admin_headers):
    # Arrange
    cat = create_category(client, admin_headers, "Comida", "GASTO")
    tx_id = _create(client, user_headers, cat).json()["id"]

    # Act
    got = client.get(f"/api/v1/transactions/{tx_id}", headers=user_headers)
    updated = client.put(
        f"/api/v1/transactions/{tx_id}",
        headers=user_headers,
        json=_tx_body(cat, amount="10.00", description=None),
    )
    deleted = client.delete(f"/api/v1/transactions/{tx_id}", headers=user_headers)
    after = client.get(f"/api/v1/transactions/{tx_id}", headers=user_headers)

    # Assert
    assert got.status_code == 200
    assert updated.status_code == 200
    assert updated.json()["amount"] == "10.00"
    assert updated.json()["description"] is None
    assert deleted.status_code == 204
    assert deleted.content == b""
    assert after.status_code == 404


def test_unknown_id_and_other_owner_are_404(client, user_headers, admin_headers):
    # Arrange
    cat = create_category(client, admin_headers, "Comida", "GASTO")
    tx_id = _create(client, user_headers, cat).json()["id"]
    other = register_and_login(client, email="otro@example.com")

    # Act
    unknown = client.get("/api/v1/transactions/999999", headers=user_headers)
    foreign = client.get(f"/api/v1/transactions/{tx_id}", headers=other)

    # Assert
    assert unknown.status_code == 404
    assert unknown.json()["code"] == "NOT_FOUND"
    assert foreign.status_code == 404


@pytest.mark.parametrize("amount", ["0", "10.555", "1000000000000.00"])
def test_invalid_amount_is_422(client, user_headers, admin_headers, amount):
    # Arrange
    cat = create_category(client, admin_headers, "Comida", "GASTO")

    # Act
    response = _create(client, user_headers, cat, amount=amount)

    # Assert
    assert response.status_code == 422


@pytest.mark.parametrize("value", ["OTRO", "2024-13-01", "1999-12-31"])
def test_invalid_type_or_date_is_422(client, user_headers, admin_headers, value):
    # Arrange
    cat = create_category(client, admin_headers, "Comida", "GASTO")
    overrides = {"type": value} if value == "OTRO" else {"transaction_date": value}

    # Act
    response = _create(client, user_headers, cat, **overrides)

    # Assert
    assert response.status_code == 422


def test_category_type_mismatch_is_400(client, user_headers, admin_headers):
    # Arrange
    income = create_category(client, admin_headers, "Salario", "INGRESO")

    # Act
    response = _create(client, user_headers, income, type="GASTO")

    # Assert
    assert response.status_code == 400
    assert response.json()["code"] == "BUSINESS_RULE_VIOLATION"


def test_nonexistent_category_is_400(client, user_headers):
    # Arrange / Act
    response = _create(client, user_headers, 999999)

    # Assert
    assert response.status_code == 400


def test_inactive_category_is_400(client, user_headers, admin_headers):
    # Arrange
    cat = create_category(client, admin_headers, "Comida", "GASTO")
    client.put(
        f"/api/v1/categories/{cat}",
        headers=admin_headers,
        json={"name": "Comida", "type": "GASTO", "description": None, "is_active": False},
    )

    # Act
    response = _create(client, user_headers, cat)

    # Assert
    assert response.status_code == 400


def test_path_id_zero_is_422_and_huge_is_404(client, user_headers):
    # Arrange / Act
    zero = client.get("/api/v1/transactions/0", headers=user_headers)
    huge = client.get("/api/v1/transactions/1180591620717411303424", headers=user_headers)

    # Assert
    assert zero.status_code == 422
    assert huge.status_code == 404


def test_filters(client, user_headers, admin_headers):
    # Arrange
    gasto = create_category(client, admin_headers, "Comida", "GASTO")
    ingreso = create_category(client, admin_headers, "Salario", "INGRESO")
    _create(client, user_headers, gasto, transaction_date="2025-06-15")
    _create(client, user_headers, gasto, transaction_date="2025-07-01")
    _create(client, user_headers, ingreso, type="INGRESO", transaction_date="2025-06-15")

    # Act
    by_type = client.get("/api/v1/transactions?type=INGRESO", headers=user_headers)
    by_cat = client.get(
        f"/api/v1/transactions?category_id={gasto}", headers=user_headers
    )
    by_range = client.get(
        "/api/v1/transactions?start_date=2025-06-01&end_date=2025-06-30",
        headers=user_headers,
    )
    empty = client.get(
        "/api/v1/transactions?category_id=999999", headers=user_headers
    )

    # Assert
    assert len(by_type.json()) == 1
    assert len(by_cat.json()) == 2
    assert len(by_range.json()) == 2
    assert empty.status_code == 200 and empty.json() == []


def test_start_after_end_is_400(client, user_headers):
    # Arrange / Act
    response = client.get(
        "/api/v1/transactions?start_date=2025-06-30&end_date=2025-06-01",
        headers=user_headers,
    )

    # Assert
    assert response.status_code == 400


def test_invalid_filter_values_are_422(client, user_headers):
    # Arrange / Act
    bad_type = client.get("/api/v1/transactions?type=OTRO", headers=user_headers)
    bad_date = client.get(
        "/api/v1/transactions?start_date=no-fecha", headers=user_headers
    )

    # Assert
    assert bad_type.status_code == 422
    assert bad_date.status_code == 422
