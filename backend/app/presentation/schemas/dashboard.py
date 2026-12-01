"""Esquemas del Dashboard (Req 32 a 35)."""

from pydantic import BaseModel

from app.domain.value_objects.enums import BudgetStatus
from app.presentation.schemas.common import MoneyOut


class SummaryResponse(BaseModel):
    month: int
    year: int
    income: MoneyOut
    expense: MoneyOut
    balance: MoneyOut


class CategoryExpenseResponse(BaseModel):
    category_id: int
    name: str
    total: MoneyOut
    percentage: MoneyOut


class MonthlySummaryResponse(BaseModel):
    month: int
    income: MoneyOut
    expense: MoneyOut
    balance: MoneyOut


class BudgetStatusResponse(BaseModel):
    budget_id: int
    category_id: int
    category_name: str
    limit: MoneyOut
    spent: MoneyOut
    percentage: MoneyOut
    status: BudgetStatus
