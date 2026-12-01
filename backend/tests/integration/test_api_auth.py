"""Pruebas de la API de autenticación (Req 18, 20, 22.6, 47.3)."""

from sqlalchemy import select

from app.core.config import Settings
from app.infrastructure.models.user import UserModel
from fastapi.testclient import TestClient


def _register(client, **overrides):
    body = {"name": "Ana", "email": "ana@example.com", "password": "contrasena-123"}
    body.update(overrides)
    return client.post("/api/v1/auth/register", json=body)


def test_register_forces_user_role_and_hides_hash(client):
    # Arrange / Act
    response = _register(client, role="ADMIN", is_active=False)

    # Assert
    assert response.status_code == 201
    data = response.json()
    assert data["role"] == "USER"
    assert data["is_active"] is True
    assert "password_hash" not in data


def test_register_stores_email_lowercase(client):
    # Arrange / Act
    response = _register(client, email="  ANA@Example.COM ")

    # Assert
    assert response.status_code == 201
    assert response.json()["email"] == "ana@example.com"


def test_register_invalid_email_is_400(client):
    # Arrange / Act
    response = _register(client, email="correo-sin-arroba")

    # Assert
    assert response.status_code == 400
    assert response.json()["code"] == "BUSINESS_RULE_VIOLATION"


def test_register_short_password_is_422_with_field(client):
    # Arrange / Act
    response = _register(client, password="corto")

    # Assert
    assert response.status_code == 422
    details = response.json()["details"]
    assert details[0]["field"] == "body.password"


def test_register_missing_field_is_422(client):
    # Arrange / Act
    response = client.post(
        "/api/v1/auth/register", json={"email": "a@b.co", "password": "contrasena-123"}
    )

    # Assert
    assert response.status_code == 422


def test_register_numeric_name_is_422(client):
    # Arrange / Act
    response = client.post(
        "/api/v1/auth/register",
        json={"name": 123, "email": "a@b.co", "password": "contrasena-123"},
    )

    # Assert
    assert response.status_code == 422


def test_duplicate_email_is_409(client):
    # Arrange
    _register(client, email="ana@example.com")

    # Act
    response = _register(client, email="ANA@EXAMPLE.COM", name="Otra")

    # Assert
    assert response.status_code == 409
    assert response.json()["code"] == "CONFLICT"


def test_login_returns_bearer_token(client):
    # Arrange
    _register(client, email="ana@example.com", password="contrasena-123")

    # Act
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "ana@example.com", "password": "contrasena-123"},
    )

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert data["token_type"] == "bearer"
    assert data["access_token"]


def test_login_unknown_email_and_bad_password_share_message(client):
    # Arrange
    _register(client, email="ana@example.com", password="contrasena-123")

    # Act
    unknown = client.post(
        "/api/v1/auth/login",
        json={"email": "nadie@example.com", "password": "contrasena-123"},
    )
    bad = client.post(
        "/api/v1/auth/login",
        json={"email": "ana@example.com", "password": "otra-contrasena"},
    )

    # Assert
    assert unknown.status_code == bad.status_code == 401
    assert unknown.json()["code"] == bad.json()["code"] == "INVALID_CREDENTIALS"
    assert unknown.json()["message"] == bad.json()["message"]


def test_login_missing_field_is_422(client):
    # Arrange / Act
    response = client.post("/api/v1/auth/login", json={"email": "a@b.co"})

    # Assert
    assert response.status_code == 422


def test_me_returns_account_data(client, user_headers):
    # Arrange / Act
    response = client.get("/api/v1/auth/me", headers=user_headers)

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "user@example.com"
    assert data["role"] == "USER"
    assert "password_hash" not in data


def test_real_hasher_stores_argon2_hash(settings: Settings):
    # Arrange: aplicación sin reemplazar el hasher, para usar Argon2 real.
    from app.infrastructure.database.base import Base
    from app.main import create_app

    app = create_app(settings)
    Base.metadata.create_all(app.state.engine)
    with TestClient(app) as test_client:
        # Act
        test_client.post(
            "/api/v1/auth/register",
            json={"name": "Ana", "email": "ana@example.com", "password": "contrasena-123"},
        )
        with app.state.session_factory() as session:
            stored = session.scalars(
                select(UserModel).where(UserModel.email == "ana@example.com")
            ).one()

        # Assert
        assert stored.password_hash.startswith("$argon2id$")
        assert "contrasena-123" not in stored.password_hash
    app.state.engine.dispose()
