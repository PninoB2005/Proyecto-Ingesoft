"""Pruebas de la API del Dashboard (Req 17.6, 32 a 35)."""

from tests.conftest import create_category, register_and_login


def _tx(client, headers, category_id, amount, day, type_="GASTO"):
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


def test_summary_without_params_uses_current_period(client, user_headers, admin_headers):
    # Arrange
    cat = create_category(client, admin_headers, "Comida", "GASTO")
    _tx(client, user_headers, cat, "10.00", "2025-06-15")

    # Act
    response = client.get("/api/v1/dashboard/summary", headers=user_headers)

    # Assert
    data = response.json()
    assert data["month"] == 6 and data["year"] == 2025
    assert data["expense"] == "10.00"


def test_summary_empty_period_is_zero(client, user_headers):
    # Arrange / Act
    response = client.get(
        "/api/v1/dashboard/summary?month=1&year=2025", headers=user_headers
    )

    # Assert
    data = response.json()
    assert data["income"] == "0.00"
    assert data["expense"] == "0.00"
    assert data["balance"] == "0.00"


def test_summary_invalid_params_are_422(client, user_headers):
    # Arrange / Act
    month0 = client.get("/api/v1/dashboard/summary?month=0", headers=user_headers)
    month13 = client.get("/api/v1/dashboard/summary?month=13", headers=user_headers)
    year99 = client.get("/api/v1/dashboard/summary?year=1999", headers=user_headers)

    # Assert
    assert month0.status_code == 422
    assert month13.status_code == 422
    assert year99.status_code == 422


def test_expenses_by_category_order_and_inactive(client, user_headers, admin_headers):
    # Arrange
    a = create_category(client, admin_headers, "Comida", "GASTO")
    b = create_category(client, admin_headers, "Transporte", "GASTO")
    _tx(client, user_headers, a, "10.00", "2025-06-01")
    _tx(client, user_headers, b, "10.00", "2025-06-02")
    _tx(client, user_headers, a, "5.00", "2025-06-03")
    client.put(
        f"/api/v1/categories/{a}",
        headers=admin_headers,
        json={"name": "Comida", "type": "GASTO", "description": None, "is_active": False},
    )

    # Act
    response = client.get(
        "/api/v1/dashboard/expenses-by-category?month=6&year=2025", headers=user_headers
    )

    # Assert
    data = response.json()
    assert data[0]["category_id"] == a and data[0]["total"] == "15.00"
    assert data[1]["category_id"] == b and data[1]["total"] == "10.00"


def test_expenses_empty_without_spend(client, user_headers):
    # Arrange / Act
    response = client.get(
        "/api/v1/dashboard/expenses-by-category?month=1&year=2025", headers=user_headers
    )

    # Assert
    assert response.json() == []


def test_monthly_summary_has_twelve_months(client, user_headers, admin_headers):
    # Arrange
    cat = create_category(client, admin_headers, "Comida", "GASTO")
    _tx(client, user_headers, cat, "10.00", "2025-03-15")

    # Act
    response = client.get(
        "/api/v1/dashboard/monthly-summary?year=2025", headers=user_headers
    )

    # Assert
    data = response.json()
    assert len(data) == 12
    assert [m["month"] for m in data] == list(range(1, 13))
    march = next(m for m in data if m["month"] == 3)
    assert march["expense"] == "10.00"


def test_budget_status_ordered_and_empty(client, user_headers, admin_headers):
    # Arrange
    cat = create_category(client, admin_headers, "Comida", "GASTO")
    client.post(
        "/api/v1/budgets",
        headers=user_headers,
        json={"category_id": cat, "limit": "100.00", "month": 6, "year": 2025},
    )

    # Act
    with_budgets = client.get(
        "/api/v1/dashboard/budget-status?month=6&year=2025", headers=user_headers
    ).json()
    empty = client.get(
        "/api/v1/dashboard/budget-status?month=1&year=2025", headers=user_headers
    ).json()

    # Assert
    assert len(with_budgets) == 1
    assert with_budgets[0]["category_name"] == "Comida"
    assert empty == []


def test_future_transaction_counts_and_other_user_excluded(
    client, user_headers, admin_headers
):
    # Arrange
    cat = create_category(client, admin_headers, "Comida", "GASTO")
    _tx(client, user_headers, cat, "10.00", "2025-06-30")  # futura respecto a 2025-06-15
    other = register_and_login(client, email="otro@example.com")
    _tx(client, other, cat, "99.00", "2025-06-15")

    # Act
    summary = client.get(
        "/api/v1/dashboard/summary?month=6&year=2025", headers=user_headers
    ).json()

    # Assert
    assert summary["expense"] == "10.00"
