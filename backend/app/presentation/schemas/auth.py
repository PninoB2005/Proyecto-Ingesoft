"""Esquemas de autenticación (Req 18, 20)."""

from pydantic import BaseModel, ConfigDict, Field

from app.domain.value_objects.password_policy import (
    MAX_PASSWORD_LENGTH,
    MIN_PASSWORD_LENGTH,
)


class RegisterRequest(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
        json_schema_extra={
            "example": {
                "name": "Ana Pérez",
                "email": "ana@example.com",
                "password": "contrasena-segura",
            }
        },
    )

    name: str
    email: str
    password: str = Field(
        min_length=MIN_PASSWORD_LENGTH, max_length=MAX_PASSWORD_LENGTH
    )


class LoginRequest(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
        json_schema_extra={
            "example": {"email": "ana@example.com", "password": "contrasena-segura"}
        },
    )

    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UpdateProfileRequest(BaseModel):
    """Campos editables del propio perfil; ambos opcionales (Req 2)."""

    model_config = ConfigDict(
        extra="ignore",
        json_schema_extra={
            "example": {"name": "Ana Pérez", "email": "ana@example.com"}
        },
    )

    name: str | None = None
    email: str | None = None


class ChangePasswordRequest(BaseModel):
    """Cambio de contraseña del propio Usuario (Req 18.5)."""

    model_config = ConfigDict(
        extra="ignore",
        json_schema_extra={
            "example": {
                "current_password": "contrasena-actual",
                "new_password": "contrasena-nueva",
            }
        },
    )

    current_password: str
    new_password: str = Field(
        min_length=MIN_PASSWORD_LENGTH, max_length=MAX_PASSWORD_LENGTH
    )
