"""Esquemas de Usuarios y administración (Req 23.1, 36.4, 36.6)."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, StrictBool

from app.domain.value_objects.enums import Role


class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    role: Role
    is_active: bool
    created_at: datetime


class UserStatusRequest(BaseModel):
    model_config = ConfigDict(
        extra="ignore", json_schema_extra={"example": {"is_active": False}}
    )

    is_active: StrictBool
