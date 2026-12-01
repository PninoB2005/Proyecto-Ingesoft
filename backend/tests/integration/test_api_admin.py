"""Pruebas de la API de administración (Req 4, 5, 36)."""

from tests.conftest import create_category, register_and_login


def _admin_user_id(client, admin_headers, email):
    users = client.get("/api/v1/admin/users", headers=admin_headers).json()
    return next(u["id"] for u in users if u["email"] == email)


def test_user_cannot_list_users(client, user_headers):
    # Arrange / Act
    response = client.get("/api/v1/admin/users", headers=user_headers)

    # Assert
    assert response.status_code == 403
    assert response.json()["code"] == "FORBIDDEN"


def test_list_is_ordered_and_only_account_data(client, admin_headers, user_headers):
    # Arrange / Act
    response = client.get("/api/v1/admin/users", headers=admin_headers)

    # Assert
    data = response.json()
    ids = [u["id"] for u in data]
    assert ids == sorted(ids)
    for u in data:
        assert "password_hash" not in u
        assert "transactions" not in u


def test_get_200_and_404(client, admin_headers, user_headers):
    # Arrange
    uid = _admin_user_id(client, admin_headers, "user@example.com")

    # Act
    found = client.get(f"/api/v1/admin/users/{uid}", headers=admin_headers)
    missing = client.get("/api/v1/admin/users/999999", headers=admin_headers)

    # Assert
    assert found.status_code == 200
    assert missing.status_code == 404


def test_deactivate_and_idempotent_repeat(client, admin_headers, user_headers):
    # Arrange
    uid = _admin_user_id(client, admin_headers, "user@example.com")

    # Act
    first = client.patch(
        f"/api/v1/admin/users/{uid}/status", headers=admin_headers, json={"is_active": False}
    )
    again = client.patch(
        f"/api/v1/admin/users/{uid}/status", headers=admin_headers, json={"is_active": False}
    )

    # Assert
    assert first.status_code == 200 and first.json()["is_active"] is False
    assert again.status_code == 200 and again.json()["is_active"] is False


def test_self_deactivation_is_400(client, admin_headers):
    # Arrange
    admin_id = _admin_user_id(client, admin_headers, "admin@example.com")

    # Act
    response = client.patch(
        f"/api/v1/admin/users/{admin_id}/status",
        headers=admin_headers,
        json={"is_active": False},
    )

    # Assert
    assert response.status_code == 400


def test_nonexistent_user_is_404(client, admin_headers):
    # Arrange / Act
    response = client.patch(
        "/api/v1/admin/users/999999/status", headers=admin_headers, json={"is_active": False}
    )

    # Assert
    assert response.status_code == 404


def test_string_is_active_is_422(client, admin_headers, user_headers):
    # Arrange
    uid = _admin_user_id(client, admin_headers, "user@example.com")

    # Act
    response = client.patch(
        f"/api/v1/admin/users/{uid}/status",
        headers=admin_headers,
        json={"is_active": "false"},
    )

    # Assert
    assert response.status_code == 422


def test_role_in_body_does_not_change_role(client, admin_headers, user_headers):
    # Arrange
    uid = _admin_user_id(client, admin_headers, "user@example.com")

    # Act
    response = client.patch(
        f"/api/v1/admin/users/{uid}/status",
        headers=admin_headers,
        json={"is_active": True, "role": "ADMIN"},
    )

    # Assert
    assert response.json()["role"] == "USER"


def test_deactivated_user_login_and_token_behaviour(client, admin_headers):
    # Arrange: crea un USER y obtén su token antes de desactivarlo.
    old_headers = register_and_login(client, email="pepe@example.com", password="clave-pepe-123")
    uid = _admin_user_id(client, admin_headers, "pepe@example.com")
    client.patch(
        f"/api/v1/admin/users/{uid}/status", headers=admin_headers, json={"is_active": False}
    )

    # Act
    good_login = client.post(
        "/api/v1/auth/login",
        json={"email": "pepe@example.com", "password": "clave-pepe-123"},
    )
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "pepe@example.com", "password": "incorrecta"},
    )
    old_token = client.get("/api/v1/auth/me", headers=old_headers)

    # Assert
    assert good_login.status_code == 401 and good_login.json()["code"] == "INACTIVE_USER"
    assert bad_login.status_code == 401 and bad_login.json()["code"] == "INVALID_CREDENTIALS"
    assert old_token.status_code == 401 and old_token.json()["code"] == "INACTIVE_USER"


def test_reactivation_restores_login(client, admin_headers):
    # Arrange
    register_and_login(client, email="ana2@example.com", password="clave-ana-1234")
    uid = _admin_user_id(client, admin_headers, "ana2@example.com")
    client.patch(
        f"/api/v1/admin/users/{uid}/status", headers=admin_headers, json={"is_active": False}
    )

    # Act
    client.patch(
        f"/api/v1/admin/users/{uid}/status", headers=admin_headers, json={"is_active": True}
    )
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "ana2@example.com", "password": "clave-ana-1234"},
    )

    # Assert
    assert login.status_code == 200
