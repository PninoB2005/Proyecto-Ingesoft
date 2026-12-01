"""Pruebas de protección de rutas y precedencia de errores (Req 22, 37.5, 37.6, 47.2)."""

import pytest

from app.core.security import PyJwtTokenService
from app.infrastructure.clock import SystemClock

PROTECTED = [
    ("POST", "/api/v1/transactions"),
    ("GET", "/api/v1/transactions"),
    ("GET", "/api/v1/transactions/1"),
    ("PUT", "/api/v1/transactions/1"),
    ("DELETE", "/api/v1/transactions/1"),
    ("POST", "/api/v1/budgets"),
    ("GET", "/api/v1/budgets"),
    ("GET", "/api/v1/budgets/1"),
    ("PUT", "/api/v1/budgets/1"),
    ("DELETE", "/api/v1/budgets/1"),
    ("GET", "/api/v1/categories"),
    ("GET", "/api/v1/categories/1"),
    ("POST", "/api/v1/categories"),
    ("PUT", "/api/v1/categories/1"),
    ("DELETE", "/api/v1/categories/1"),
    ("GET", "/api/v1/dashboard/summary"),
    ("GET", "/api/v1/dashboard/expenses-by-category"),
    ("GET", "/api/v1/dashboard/monthly-summary"),
    ("GET", "/api/v1/dashboard/budget-status"),
    ("GET", "/api/v1/auth/me"),
    ("GET", "/api/v1/admin/users"),
    ("GET", "/api/v1/admin/users/1"),
    ("PATCH", "/api/v1/admin/users/1/status"),
]

ADMIN_ONLY = [
    ("POST", "/api/v1/categories"),
    ("PUT", "/api/v1/categories/1"),
    ("DELETE", "/api/v1/categories/1"),
    ("GET", "/api/v1/admin/users"),
    ("GET", "/api/v1/admin/users/1"),
    ("PATCH", "/api/v1/admin/users/1/status"),
]


def test_protected_operations_count():
    # Arrange / Act / Assert
    assert len(PROTECTED) == 23


@pytest.mark.parametrize(("method", "path"), PROTECTED)
def test_without_token_is_401(client, method, path):
    # Arrange / Act
    response = client.request(method, path, json={})

    # Assert
    assert response.status_code == 401
    assert response.json()["code"] == "NOT_AUTHENTICATED"
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_basic_scheme_is_not_authenticated(client):
    # Arrange / Act
    response = client.get("/api/v1/auth/me", headers={"Authorization": "Basic abc"})

    # Assert
    assert response.status_code == 401
    assert response.json()["code"] == "NOT_AUTHENTICATED"


class _ClockHourAgo:
    def now(self):
        from datetime import datetime, timedelta, timezone

        return datetime.now(timezone.utc) - timedelta(hours=1)

    def today(self):
        return self.now().date()


def _bad_tokens(settings):
    other_key = PyJwtTokenService(
        "otra-clave-de-prueba-con-mas-de-32-caracteres", "HS256", 30, SystemClock()
    )
    expired = PyJwtTokenService(
        settings.secret_key, settings.algorithm, 1, _ClockHourAgo()
    )
    nonexistent = PyJwtTokenService(
        settings.secret_key, settings.algorithm, 30, SystemClock()
    )
    return {
        "malformed": "no-es-un-token",
        "wrong_key": other_key.issue(1),
        "expired": expired.issue(1),
        "nonexistent_user": nonexistent.issue(999999),
    }


@pytest.mark.parametrize(
    "kind", ["malformed", "wrong_key", "expired", "nonexistent_user"]
)
def test_invalid_tokens_are_401_invalid_token(client, settings, kind):
    # Arrange
    token = _bad_tokens(settings)[kind]

    # Act
    response = client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}
    )

    # Assert
    assert response.status_code == 401
    assert response.json()["code"] == "INVALID_TOKEN"


@pytest.mark.parametrize(("method", "path"), ADMIN_ONLY)
def test_admin_only_with_user_role_is_403(client, user_headers, method, path):
    # Arrange / Act
    response = client.request(method, path, headers=user_headers, json={})

    # Assert
    assert response.status_code == 403
    assert response.json()["code"] == "FORBIDDEN"


def test_malformed_json_without_token_is_401(client):
    # Arrange / Act: el cuerpo malformado no debe adelantarse a la autenticación.
    response = client.post(
        "/api/v1/transactions",
        content="{no es json",
        headers={"Content-Type": "application/json"},
    )

    # Assert
    assert response.status_code == 401


def test_user_role_on_admin_route_is_403_before_body_validation(client, user_headers):
    # Arrange / Act: cuerpo inválido en ruta ADMIN con rol USER da 403, no 422.
    response = client.post(
        "/api/v1/categories", headers=user_headers, json={"name": 123}
    )

    # Assert
    assert response.status_code == 403
