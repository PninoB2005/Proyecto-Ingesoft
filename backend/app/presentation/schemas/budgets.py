"""Esquemas de Presupuestos (Req 29)."""

from pydantic import BaseModel, ConfigDict, Field, PositiveInt

from app.domain.value_objects.enums import BudgetStatus
from app.presentation.schemas.common import MoneyOut, PositiveMoney


class BudgetRequest(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
        json_schema_extra={
            "example": {
                "category_id": 1,
                "limit": "500.00",
                "month": 6,
                "year": 2025,
            }
        },
    )

    category_id: PositiveInt
    limit: PositiveMoney
    month: int = Field(ge=1, le=12)
    year: int = Field(ge=2000, le=2100)


class BudgetResponse(BaseModel):
    id: int
    category_id: int
    limit: MoneyOut
    month: int
    year: int
    spent: MoneyOut
    percentage: MoneyOut
    status: BudgetStatus
