"""Esquemas de Transacciones (Req 26)."""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, PositiveInt

from app.domain.value_objects.enums import MovementType
from app.presentation.schemas.common import MoneyOut, PositiveMoney, SupportedDate


class TransactionRequest(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
        json_schema_extra={
            "example": {
                "type": "GASTO",
                "amount": "25.30",
                "category_id": 1,
                "transaction_date": "2025-06-15",
                "description": "Almuerzo",
            }
        },
    )

    type: MovementType
    amount: PositiveMoney
    category_id: PositiveInt
    transaction_date: SupportedDate
    description: str | None = None


class TransactionResponse(BaseModel):
    id: int
    type: MovementType
    amount: MoneyOut
    category_id: int
    transaction_date: date
    description: str | None
    created_at: datetime
