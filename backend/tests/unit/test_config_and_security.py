"""Pruebas unitarias de la Configuración y de los adaptadores de seguridad.

Configuración (Req 23.3 a 23.6, 24.1): ``load_settings`` rechaza ``SECRET_KEY``
ausente o corta, ``ALGORITHM`` no permitido y ``ACCESS_TOKEN_EXPIRE_MINUTES``
fuera de rango o no entero con un ``ConfigurationError`` que nombra la variable
y omite el valor recibido. Cada prueba cambia al directorio temporal
(``monkeypatch.chdir``) para no leer ningún ``.env`` y fija o borra
explícitamente cada variable de entorno.

Seguridad (Req 19.2, 21.2, 21.3, 21.5): el hash Argon2id, los claims del
Token_de_Acceso y el rechazo de tokens inválidos con ``TokenError``.
"""

from datetime import date, datetime, timedelta, timezone

import jwt
import pytest

from app.application.exceptions import TokenError
from app.core.config import load_settings
from app.core.exceptions import ConfigurationError
from app.core.security import Argon2PasswordHasher, PyJwtTokenService
from tests.fakes import FixedClock

_CONFIG_VARIABLES = (
    "DATABASE_URL",
    "SECRET_KEY",
    "ALGORITHM",
    "ACCESS_TOKEN_EXPIRE_MINUTES",
    "CORS_ORIGINS",
)
# 64 caracteres o más para que PyJWT no advierta al firmar con HS512.
_VALID_SECRET_KEY = "unit-test-secret-key-0123456789-abcdef-" + "s" * 32
_OTHER_SECRET_KEY = "another-secret-key-9876543210-zyxwvu-" + "o" * 32
_EXPIRE_MESSAGE = (
    "La variable ACCESS_TOKEN_EXPIRE_MINUTES debe ser un número entero entre 1 y 1440."
)


@pytest.fixture
def isolated_env(monkeypatch, tmp_path):
    """Directorio sin ``.env`` y sin variables de Configuración definidas."""
    monkeypatch.chdir(tmp_path)
    for name in _CONFIG_VARIABLES:
        monkeypatch.delenv(name, raising=False)
    return monkeypatch


class _HourAgoClock:
    """Reloj cuya hora actual es una hora antes de la hora real (UTC)."""

    def now(self) -> datetime:
        return datetime.now(timezone.utc) - timedelta(hours=1)

    def today(self) -> date:
        return self.now().date()


def _service(expire_minutes: int = 30, clock=None) -> PyJwtTokenService:
    return PyJwtTokenService(
        secret_key=_VALID_SECRET_KEY,
        algorithm="HS256",
        expire_minutes=expire_minutes,
        clock=clock if clock is not None else FixedClock(date(2024, 3, 10)),
    )


def _current_claims(**overrides) -> dict:
    """Claims vigentes según la hora real; ``None`` elimina el claim."""
    issued_at = int(datetime.now(timezone.utc).timestamp())
    claims = {"sub": "7", "iat": issued_at, "exp": issued_at + 600}
    for name, value in overrides.items():
        if value is None:
            claims.pop(name)
        else:
            claims[name] = value
    return claims


# --- Configuración -----------------------------------------------------------


def test_missing_secret_key_raises_configuration_error_naming_variable(isolated_env):
    # Arrange
    # isolated_env ya borró SECRET_KEY y no hay ``.env`` en el directorio actual.

    # Act
    with pytest.raises(ConfigurationError) as exc_info:
        load_settings()

    # Assert
    assert exc_info.type is ConfigurationError
    assert str(exc_info.value) == "La variable SECRET_KEY es obligatoria."
    assert exc_info.value.__cause__ is None
    assert exc_info.value.__suppress_context__ is True


def test_secret_key_of_31_characters_raises_without_echoing_value(isolated_env):
    # Arrange
    short_key = "K" * 30 + "Z"
    isolated_env.setenv("SECRET_KEY", short_key)

    # Act
    with pytest.raises(ConfigurationError) as exc_info:
        load_settings()

    # Assert
    message = str(exc_info.value)
    assert exc_info.type is ConfigurationError
    assert "SECRET_KEY" in message
    assert short_key not in message
    assert "KZ" not in message


def test_algorithm_rs256_raises_configuration_error_naming_variable(isolated_env):
    # Arrange
    isolated_env.setenv("SECRET_KEY", _VALID_SECRET_KEY)
    isolated_env.setenv("ALGORITHM", "RS256")

    # Act
    with pytest.raises(ConfigurationError) as exc_info:
        load_settings()

    # Assert
    message = str(exc_info.value)
    assert exc_info.type is ConfigurationError
    assert "ALGORITHM" in message
    assert "RS256" not in message
    assert _VALID_SECRET_KEY not in message


@pytest.mark.parametrize("raw_minutes", ["0", "1441", "abc"])
def test_invalid_expire_minutes_raise_configuration_error_without_value(
    isolated_env, raw_minutes
):
    # Arrange
    isolated_env.setenv("SECRET_KEY", _VALID_SECRET_KEY)
    isolated_env.setenv("ACCESS_TOKEN_EXPIRE_MINUTES", raw_minutes)

    # Act
    with pytest.raises(ConfigurationError) as exc_info:
        load_settings()

    # Assert
    message = str(exc_info.value)
    assert exc_info.type is ConfigurationError
    # El texto fijo contiene "1" y "1440"; la igualdad exacta prueba que "0"
    # no se añadió y las comprobaciones de abajo cubren "1441" y "abc".
    assert message == _EXPIRE_MESSAGE
    assert "1441" not in message
    assert "abc" not in message
    assert exc_info.value.__cause__ is None


def test_defaults_apply_when_only_secret_key_is_set(isolated_env):
    # Arrange
    isolated_env.setenv("SECRET_KEY", _VALID_SECRET_KEY)

    # Act
    settings = load_settings()

    # Assert
    assert settings.algorithm == "HS256"
    assert settings.access_token_expire_minutes == 30
    assert settings.database_url == "sqlite:///./budgetly.db"
    assert settings.cors_origins == "http://localhost:5173"
    assert settings.cors_origin_list == ["http://localhost:5173"]
    assert settings.secret_key == _VALID_SECRET_KEY


def test_cors_origin_list_strips_spaces_and_drops_empty_items(isolated_env):
    # Arrange
    isolated_env.setenv("SECRET_KEY", _VALID_SECRET_KEY)
    isolated_env.setenv(
        "CORS_ORIGINS", "  http://localhost:5173 ,,http://127.0.0.1:3000  , ,"
    )

    # Act
    settings = load_settings()

    # Assert
    assert settings.cors_origin_list == [
        "http://localhost:5173",
        "http://127.0.0.1:3000",
    ]


# --- Seguridad: hash de contraseñas -------------------------------------------


def test_default_hasher_produces_argon2id_encoded_hash():
    # Arrange
    hasher = Argon2PasswordHasher()

    # Act
    password_hash = hasher.hash("Clave-Segura-123")

    # Assert
    assert password_hash.startswith("$argon2id$")


# --- Seguridad: Token_de_Acceso -----------------------------------------------


def test_issued_token_contains_only_sub_iat_exp_with_configured_lifetime():
    # Arrange
    minutes = 45
    service = _service(expire_minutes=minutes)

    # Act
    token = service.issue(42)

    # Assert
    claims = jwt.decode(token, options={"verify_signature": False})
    assert set(claims) == {"sub", "iat", "exp"}
    assert claims["sub"] == "42"
    assert claims["iat"] == int(FixedClock(date(2024, 3, 10)).now().timestamp())
    assert claims["exp"] - claims["iat"] == minutes * 60
    assert jwt.get_unverified_header(token)["alg"] == "HS256"


def test_valid_token_decodes_to_user_id():
    # Arrange
    service = _service()
    token = jwt.encode(_current_claims(), _VALID_SECRET_KEY, algorithm="HS256")

    # Act
    user_id = service.decode(token)

    # Assert
    assert user_id == 7


def test_expired_token_raises_token_error():
    # Arrange
    service = _service(expire_minutes=1, clock=_HourAgoClock())
    token = service.issue(7)

    # Act
    with pytest.raises(TokenError) as exc_info:
        service.decode(token)

    # Assert
    assert exc_info.type is TokenError


@pytest.mark.parametrize(
    ("overrides", "key", "algorithm"),
    [
        pytest.param({}, _OTHER_SECRET_KEY, "HS256", id="otra_clave"),
        pytest.param({}, _VALID_SECRET_KEY, "HS512", id="alg_hs512"),
        pytest.param({"sub": None}, _VALID_SECRET_KEY, "HS256", id="sin_sub"),
        pytest.param({"exp": None}, _VALID_SECRET_KEY, "HS256", id="sin_exp"),
        pytest.param({"sub": "abc"}, _VALID_SECRET_KEY, "HS256", id="sub_no_numerico"),
    ],
)
def test_invalid_tokens_raise_token_error(overrides, key, algorithm):
    # Arrange
    service = _service()
    token = jwt.encode(_current_claims(**overrides), key, algorithm=algorithm)

    # Act
    with pytest.raises(TokenError) as exc_info:
        service.decode(token)

    # Assert
    assert exc_info.type is TokenError
