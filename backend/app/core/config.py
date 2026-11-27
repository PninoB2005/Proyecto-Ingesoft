"""Configuración del Backend leída de variables de entorno o de `.env` (Req 23, 24.1, 25.1)."""

from pydantic import Field, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.exceptions import ConfigurationError

MIN_SECRET_KEY_LENGTH = 32
ALLOWED_ALGORITHMS = ("HS256", "HS384", "HS512")
MIN_EXPIRE_MINUTES = 1
MAX_EXPIRE_MINUTES = 1440

_SETTINGS_CONFIG = SettingsConfigDict(
    env_file=".env",
    env_file_encoding="utf-8",
    extra="ignore",
    case_sensitive=False,
)

_SECRET_KEY_MESSAGE = (
    f"La variable SECRET_KEY debe tener al menos {MIN_SECRET_KEY_LENGTH} caracteres."
)
_ALGORITHM_MESSAGE = (
    "La variable ALGORITHM debe ser uno de: " + ", ".join(ALLOWED_ALGORITHMS) + "."
)
_EXPIRE_MESSAGE = (
    "La variable ACCESS_TOKEN_EXPIRE_MINUTES debe ser un número entero entre "
    f"{MIN_EXPIRE_MINUTES} y {MAX_EXPIRE_MINUTES}."
)

# Mensaje por campo cuando pydantic rechaza el valor; nunca incluye el valor recibido.
_FIELD_MESSAGES = {
    "secret_key": _SECRET_KEY_MESSAGE,
    "algorithm": _ALGORITHM_MESSAGE,
    "access_token_expire_minutes": _EXPIRE_MESSAGE,
}


class Settings(BaseSettings):
    """Configuración principal (Req 23.2, 23.6, 23.7)."""

    model_config = _SETTINGS_CONFIG

    database_url: str = "sqlite:///./budgetly.db"
    secret_key: str = Field(repr=False)
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    cors_origins: str = "http://localhost:5173"

    @property
    def cors_origin_list(self) -> list[str]:
        """Orígenes separados por comas, sin espacios ni elementos vacíos (DT8, Req 24.1)."""
        origins = (origin.strip() for origin in self.cors_origins.split(","))
        return [origin for origin in origins if origin]


class InitialAdminSettings(BaseSettings):
    """Variables `INITIAL_ADMIN_*` de la Utilidad_de_Inicialización (Req 25.1)."""

    model_config = _SETTINGS_CONFIG

    initial_admin_name: str | None = None
    initial_admin_email: str | None = None
    initial_admin_password: str | None = Field(default=None, repr=False)


def _validation_error_message(error: ValidationError) -> str:
    """Traduce el error de pydantic a un mensaje en español sin el valor recibido."""
    messages: list[str] = []
    for detail in error.errors(include_input=False, include_url=False):
        field = str(detail["loc"][0]) if detail["loc"] else ""
        if detail["type"] == "missing":
            message = f"La variable {field.upper()} es obligatoria."
        else:
            message = _FIELD_MESSAGES.get(
                field, f"La variable {field.upper()} tiene un valor inválido."
            )
        if message not in messages:
            messages.append(message)
    return " ".join(messages)


def _validate(settings: Settings) -> None:
    """Reglas de Req 23.3 a 23.5."""
    if len(settings.secret_key) < MIN_SECRET_KEY_LENGTH:
        raise ConfigurationError(_SECRET_KEY_MESSAGE)
    if settings.algorithm not in ALLOWED_ALGORITHMS:
        raise ConfigurationError(_ALGORITHM_MESSAGE)
    minutes = settings.access_token_expire_minutes
    if not MIN_EXPIRE_MINUTES <= minutes <= MAX_EXPIRE_MINUTES:
        raise ConfigurationError(_EXPIRE_MESSAGE)


def load_settings() -> Settings:
    """Lee y valida la Configuración; lanza `ConfigurationError` si es inválida."""
    try:
        settings = Settings()
    except ValidationError as error:
        # `from None` evita encadenar el error de pydantic, cuyo texto incluye el valor.
        raise ConfigurationError(_validation_error_message(error)) from None
    _validate(settings)
    return settings
