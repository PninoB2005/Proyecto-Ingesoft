"""Pruebas de la API de Presupuestos (Req 14, 15, 16, 29, 30)."""

from tests.conftest import create_category, register_and_login


def _budget_body(category_id, **overrides):
    body = {"category_id": category_id, "limit": "500.00", "month": 6, "year": 2025}
    body.update(overrides)
    return body


def _tx(client, headers, category_id, amount, day="2025-06-15", type_="GASTO"):
    return client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "type": type_,
            "amount": amount,
            "category_id": category_id,
            "transaction_date": day,
            "description": None,
        },
    )


def test_create_returns_201_with_zero_evaluation(client, user_headers, admin_headers):
    # Arrange
    cat = create_category(client, admin_headers, "Comida", "GASTO")

    # Act
    response = client.post(
        "/api/v1/budgets", headers=user_headers, json=_budget_body(cat)
    )

    # Assert
    assert response.status_code == 201
    data = response.json()
    assert data["spent"] == "0.00"
    assert data["percentage"] == "0.00"
    assert data["status"] == "OK"


def test_duplicate_is_409(client, user_headers, admin_headers):
    # Arrange
    cat = create_category(client, admin_headers, "Comida", "GASTO")
    client.post("/api/v1/budgets", headers=user_headers, json=_budget_body(cat))

    # Act
    response = client.post(
        "/api/v1/budgets", headers=user_headers, json=_budget_body(cat, limit="999.00")
    )

    # Assert
    assert response.status_code == 409
    assert response.json()["code"] == "CONFLICT"


def test_same_slot_for_other_user_is_201(client, user_headers, admin_headers):
    # Arrange
    cat = create_category(client, admin_headers, "Comida", "GASTO")
    client.post("/api/v1/budgets", headers=user_headers, json=_budget_body(cat))
    other = register_and_login(client, email="otro@example.com")

    # Act
    response = client.post("/api/v1/budgets", headers=other, json=_budget_body(cat))

    # Assert
    assert response.status_code == 201


def test_income_category_is_400(client, user_headers, admin_headers):
    # Arrange
    income = create_category(client, admin_headers, "Salario", "INGRESO")

    # Act
    response = client.post(
        "/api/v1/budgets", headers=user_headers, json=_budget_body(income)
    )

    # Assert
    assert response.status_code == 400


def test_invalid_limit_and_month_are_422(client, user_headers, admin_headers):
    # Arrange
    cat = create_category(client, admin_headers, "Comida", "GASTO")

    # Act
    bad_limit = client.post(
        "/api/v1/budgets", headers=user_headers, json=_budget_body(cat, limit="0")
    )
    bad_month = client.post(
        "/api/v1/budgets", headers=user_headers, json=_budget_body(cat, month=13)
    )

    # Assert
    assert bad_limit.status_code == 422
    assert bad_month.status_code == 422


def test_crud_own_and_foreign(client, user_headers, admin_headers):
    # Arrange
    cat = create_category(client, admin_headers, "Comida", "GASTO")
    budget_id = client.post(
        "/api/v1/budgets", headers=user_headers, json=_budget_body(cat)
    ).json()["id"]
    other = register_and_login(client, email="otro@example.com")

    # Act
    got = client.get(f"/api/v1/budgets/{budget_id}", headers=user_headers)
    updated = client.put(
        f"/api/v1/budgets/{budget_id}",
        headers=user_headers,
        json=_budget_body(cat, limit="800.00"),
    )
    foreign = client.get(f"/api/v1/budgets/{budget_id}", headers=other)
    deleted = client.delete(f"/api/v1/budgets/{budget_id}", headers=user_headers)

    # Assert
    assert got.status_code == 200
    assert updated.status_code == 200 and updated.json()["limit"] == "800.00"
    assert foreign.status_code == 404
    assert deleted.status_code == 204


def test_update_to_other_slot_is_409(client, user_headers, admin_headers):
    # Arrange
    cat = create_category(client, admin_headers, "Comida", "GASTO")
    client.post(
        "/api/v1/budgets", headers=user_headers, json=_budget_body(cat, month=5)
    )
    b2 = client.post(
        "/api/v1/budgets", headers=user_headers, json=_budget_body(cat, month=6)
    ).json()["id"]

    # Act
    response = client.put(
        f"/api/v1/budgets/{b2}", headers=user_headers, json=_budget_body(cat, month=5)
    )

    # Assert
    assert response.status_code == 409


def test_warning_and_exceeded_with_future_transaction(
    client, user_headers, admin_headers
):
    # Arrange
    cat = create_category(client, admin_headers, "Comida", "GASTO")
    budget_id = client.post(
        "/api/v1/budgets", headers=user_headers, json=_budget_body(cat, limit="100.00")
    ).json()["id"]
    # Gasto al 80% exacto (incluye una fecha del Período, 2025-06).
    _tx(client, user_headers, cat, "80.00", day="2025-06-30")

    # Act
    warning = client.get(f"/api/v1/budgets/{budget_id}", headers=user_headers).json()
    _tx(client, user_headers, cat, "30.00", day="2025-06-10")
    exceeded = client.get(f"/api/v1/budgets/{budget_id}", headers=user_headers).json()

    # Assert
    assert warning["status"] == "WARNING"
    assert exceeded["status"] == "EXCEEDED"


def test_delete_keeps_transactions(client, user_headers, admin_headers):
    # Arrange
    cat = create_category(client, admin_headers, "Comida", "GASTO")
    budget_id = client.post(
        "/api/v1/budgets", headers=user_headers, json=_budget_body(cat)
    ).json()["id"]
    _tx(client, user_headers, cat, "10.00")

    # Act
    client.delete(f"/api/v1/budgets/{budget_id}", headers=user_headers)
    transactions = client.get("/api/v1/transactions", headers=user_headers).json()

    # Assert
    assert len(transactions) == 1
