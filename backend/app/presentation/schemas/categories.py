"""Esquemas de Categorías (Req 31.3, 31.9, DT10)."""

from pydantic import BaseModel, ConfigDict, StrictBool

from app.domain.value_objects.enums import MovementType


class CategoryCreateRequest(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
        json_schema_extra={
            "example": {
                "name": "Alimentación",
                "type": "GASTO",
                "description": "Comida y mercado",
            }
        },
    )

    name: str
    type: MovementType
    description: str | None = None


class CategoryUpdateRequest(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
        json_schema_extra={
            "example": {
                "name": "Alimentación",
                "type": "GASTO",
                "description": "Comida y mercado",
                "is_active": True,
            }
        },
    )

    name: str
    type: MovementType
    description: str | None = None
    is_active: StrictBool


class CategoryResponse(BaseModel):
    id: int
    name: str
    type: MovementType
    description: str | None
    is_active: bool
