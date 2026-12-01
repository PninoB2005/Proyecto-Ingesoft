"""Pruebas de errores generales y CORS (Req 24, 37.7 a 37.9, 38)."""

import logging

from fastapi.testclient import TestClient

from app.presentation.api.dependencies.use_cases import get_list_categories


def test_unknown_route_is_404(client):
    # Arrange / Act
    response = client.get("/api/v1/no-existe")

    # Assert
    assert response.status_code == 404
    assert response.json()["code"] == "NOT_FOUND"


def test_method_not_allowed_is_405(client, user_headers):
    # Arrange / Act
    response = client.request("DELETE", "/api/v1/auth/me", headers=user_headers)

    # Assert
    assert response.status_code == 405
    assert response.json()["code"] == "METHOD_NOT_ALLOWED"


def test_error_response_shape_and_headers(client):
    # Arrange / Act
    response = client.get("/api/v1/no-existe")

    # Assert
    body = response.json()
    assert set(body) == {"code", "message", "details"}
    assert body["details"] == []
    assert response.headers["content-type"].startswith("application/json")


def test_unhandled_error_is_500_generic(app, user_headers, caplog):
    # Arrange
    def _boom():
        raise RuntimeError("detalle interno secreto")

    app.dependency_overrides[get_list_categories] = _boom
    raising_client = TestClient(app, raise_server_exceptions=False)

    # Act
    with caplog.at_level(logging.ERROR):
        response = raising_client.get("/api/v1/categories", headers=user_headers)

    # Assert
    assert response.status_code == 500
    assert response.json()["code"] == "INTERNAL_ERROR"
    assert "secreto" not in response.text
    assert "RuntimeError" in caplog.text
    del app.dependency_overrides[get_list_categories]


def test_validation_details_hide_input(client, user_headers, admin_headers):
    # Arrange
    from tests.conftest import create_category

    cat = create_category(client, admin_headers, "Comida", "GASTO")

    # Act
    response = client.post(
        "/api/v1/transactions",
        headers=user_headers,
        json={
            "type": "GASTO",
            "amount": "0",
            "category_id": cat,
            "transaction_date": "2025-06-15",
            "description": None,
        },
    )

    # Assert
    assert response.status_code == 422
    details = response.json()["details"]
    assert details and all("input" not in d for d in details)


def test_cors_allowed_origin_echoes_header(client):
    # Arrange / Act
    response = client.get(
        "/api/v1/categories",
        headers={"Origin": "http://localhost:5173", "Authorization": "Bearer x"},
    )

    # Assert
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_cors_disallowed_origin_has_no_header(client):
    # Arrange / Act
    response = client.get(
        "/api/v1/categories",
        headers={"Origin": "http://evil.example", "Authorization": "Bearer x"},
    )

    # Assert
    assert "access-control-allow-origin" not in response.headers


def test_cors_preflight_allowed_lists_methods_and_headers(client):
    # Arrange / Act
    response = client.options(
        "/api/v1/transactions",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Authorization,Content-Type",
        },
    )

    # Assert
    assert response.status_code == 200
    allow_methods = response.headers.get("access-control-allow-methods", "")
    for method in ("GET", "POST", "PUT", "PATCH", "DELETE"):
        assert method in allow_methods


def test_cors_preflight_rejected_is_json_400(client):
    # Arrange / Act
    response = client.options(
        "/api/v1/transactions",
        headers={
            "Origin": "http://evil.example",
            "Access-Control-Request-Method": "POST",
        },
    )

    # Assert
    assert response.status_code == 400
    assert response.headers["content-type"].startswith("application/json")
    assert response.json()["code"] == "VALIDATION_ERROR"
