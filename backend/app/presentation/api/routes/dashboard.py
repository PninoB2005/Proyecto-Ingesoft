"""Router del Dashboard (Req 32 a 35)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.application.dto import (
    BudgetStatusView,
    CategoryExpenseView,
    MonthlySummaryView,
    SummaryView,
)
from app.application.use_cases.dashboard.get_budget_status import GetBudgetStatus
from app.application.use_cases.dashboard.get_expenses_by_category import (
    GetExpensesByCategory,
)
from app.application.use_cases.dashboard.get_monthly_summary import GetMonthlySummary
from app.application.use_cases.dashboard.get_summary import GetSummary
from app.domain.entities.user import User
from app.presentation.api.dependencies.auth import get_current_user
from app.presentation.api.dependencies.use_cases import (
    get_get_budget_status,
    get_get_expenses_by_category,
    get_get_monthly_summary,
    get_get_summary,
)
from app.presentation.api.openapi import error_responses
from app.presentation.api.routing import AppRoute
from app.presentation.schemas.dashboard import (
    BudgetStatusResponse,
    CategoryExpenseResponse,
    MonthlySummaryResponse,
    SummaryResponse,
)

router = APIRouter(prefix="/dashboard", tags=["dashboard"], route_class=AppRoute)

Month = Annotated[int | None, Query(ge=1, le=12)]
Year = Annotated[int | None, Query(ge=2000, le=2100)]


@router.get(
    "/summary",
    summary="Resumen del período",
    response_model=SummaryResponse,
    status_code=200,
    responses=error_responses(401, 422),
)
def summary(
    user: User = Depends(get_current_user),
    use_case: GetSummary = Depends(get_get_summary),
    month: Month = None,
    year: Year = None,
) -> SummaryResponse:
    view: SummaryView = use_case.execute(user, month, year)
    return SummaryResponse(
        month=view.month,
        year=view.year,
        income=view.income,
        expense=view.expense,
        balance=view.balance,
    )


@router.get(
    "/expenses-by-category",
    summary="Gastos por categoría",
    response_model=list[CategoryExpenseResponse],
    status_code=200,
    responses=error_responses(401, 422),
)
def expenses_by_category(
    user: User = Depends(get_current_user),
    use_case: GetExpensesByCategory = Depends(get_get_expenses_by_category),
    month: Month = None,
    year: Year = None,
) -> list[CategoryExpenseResponse]:
    views: list[CategoryExpenseView] = use_case.execute(user, month, year)
    return [
        CategoryExpenseResponse(
            category_id=v.category_id, name=v.name, total=v.total, percentage=v.percentage
        )
        for v in views
    ]


@router.get(
    "/monthly-summary",
    summary="Resumen mensual del año",
    response_model=list[MonthlySummaryResponse],
    status_code=200,
    responses=error_responses(401, 422),
)
def monthly_summary(
    user: User = Depends(get_current_user),
    use_case: GetMonthlySummary = Depends(get_get_monthly_summary),
    year: Year = None,
) -> list[MonthlySummaryResponse]:
    views: list[MonthlySummaryView] = use_case.execute(user, year)
    return [
        MonthlySummaryResponse(
            month=v.month, income=v.income, expense=v.expense, balance=v.balance
        )
        for v in views
    ]


@router.get(
    "/budget-status",
    summary="Estado de los presupuestos",
    response_model=list[BudgetStatusResponse],
    status_code=200,
    responses=error_responses(401, 422),
)
def budget_status(
    user: User = Depends(get_current_user),
    use_case: GetBudgetStatus = Depends(get_get_budget_status),
    month: Month = None,
    year: Year = None,
) -> list[BudgetStatusResponse]:
    views: list[BudgetStatusView] = use_case.execute(user, month, year)
    return [
        BudgetStatusResponse(
            budget_id=v.budget.id,
            category_id=v.budget.category_id,
            category_name=v.category_name,
            limit=v.budget.limit.amount,
            spent=v.evaluation.spent,
            percentage=v.evaluation.percentage,
            status=v.evaluation.status,
        )
        for v in views
    ]
