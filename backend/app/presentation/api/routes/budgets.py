"""Router de Presupuestos (Req 29, 30)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path

from app.application.dto import BudgetCommand, BudgetView
from app.application.use_cases.budgets.create_budget import CreateBudget
from app.application.use_cases.budgets.delete_budget import DeleteBudget
from app.application.use_cases.budgets.get_budget import GetBudget
from app.application.use_cases.budgets.list_budgets import ListBudgets
from app.application.use_cases.budgets.update_budget import UpdateBudget
from app.domain.entities.user import User
from app.presentation.api.dependencies.auth import get_current_user
from app.presentation.api.dependencies.use_cases import (
    get_create_budget,
    get_delete_budget,
    get_get_budget,
    get_list_budgets,
    get_update_budget,
)
from app.presentation.api.openapi import error_responses
from app.presentation.api.routing import AppRoute
from app.presentation.schemas.budgets import BudgetRequest, BudgetResponse

router = APIRouter(prefix="/budgets", tags=["budgets"], route_class=AppRoute)

BudgetId = Annotated[int, Path(gt=0)]


def _response(view: BudgetView) -> BudgetResponse:
    budget = view.budget
    evaluation = view.evaluation
    return BudgetResponse(
        id=budget.id,
        category_id=budget.category_id,
        limit=budget.limit.amount,
        month=budget.period.month,
        year=budget.period.year,
        spent=evaluation.spent,
        percentage=evaluation.percentage,
        status=evaluation.status,
    )


def _command(body: BudgetRequest) -> BudgetCommand:
    return BudgetCommand(
        category_id=body.category_id,
        limit=body.limit,
        month=body.month,
        year=body.year,
    )


@router.post(
    "",
    summary="Crear un presupuesto",
    response_model=BudgetResponse,
    status_code=201,
    responses=error_responses(400, 401, 409, 422),
)
def create(
    body: BudgetRequest,
    user: User = Depends(get_current_user),
    use_case: CreateBudget = Depends(get_create_budget),
) -> BudgetResponse:
    return _response(use_case.execute(user, _command(body)))


@router.get(
    "",
    summary="Listar presupuestos",
    response_model=list[BudgetResponse],
    status_code=200,
    responses=error_responses(401),
)
def list_budgets(
    user: User = Depends(get_current_user),
    use_case: ListBudgets = Depends(get_list_budgets),
) -> list[BudgetResponse]:
    return [_response(view) for view in use_case.execute(user)]


@router.get(
    "/{budget_id}",
    summary="Consultar un presupuesto",
    response_model=BudgetResponse,
    status_code=200,
    responses=error_responses(401, 404),
)
def get_budget(
    budget_id: BudgetId,
    user: User = Depends(get_current_user),
    use_case: GetBudget = Depends(get_get_budget),
) -> BudgetResponse:
    return _response(use_case.execute(user, budget_id))


@router.put(
    "/{budget_id}",
    summary="Modificar un presupuesto",
    response_model=BudgetResponse,
    status_code=200,
    responses=error_responses(400, 401, 404, 409, 422),
)
def update(
    budget_id: BudgetId,
    body: BudgetRequest,
    user: User = Depends(get_current_user),
    use_case: UpdateBudget = Depends(get_update_budget),
) -> BudgetResponse:
    return _response(use_case.execute(user, budget_id, _command(body)))


@router.delete(
    "/{budget_id}",
    summary="Eliminar un presupuesto",
    status_code=204,
    responses=error_responses(401, 404),
)
def delete(
    budget_id: BudgetId,
    user: User = Depends(get_current_user),
    use_case: DeleteBudget = Depends(get_delete_budget),
) -> None:
    use_case.execute(user, budget_id)
