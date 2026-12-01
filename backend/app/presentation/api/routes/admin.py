"""Router de administración de Usuarios (Req 36, D3)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path

from app.application.use_cases.auth.change_user_status import ChangeUserStatus
from app.application.use_cases.auth.get_user import GetUser
from app.application.use_cases.auth.list_users import ListUsers
from app.domain.entities.user import User
from app.presentation.api.dependencies.auth import require_admin
from app.presentation.api.dependencies.use_cases import (
    get_change_user_status,
    get_get_user,
    get_list_users,
)
from app.presentation.api.openapi import error_responses
from app.presentation.api.routing import AppRoute
from app.presentation.schemas.users import UserResponse, UserStatusRequest

router = APIRouter(prefix="/admin", tags=["admin"], route_class=AppRoute)

UserId = Annotated[int, Path(gt=0)]


def _user_response(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        name=user.name,
        email=user.email.value,
        role=user.role,
        is_active=user.is_active,
        created_at=user.created_at,
    )


@router.get(
    "/users",
    summary="Listar usuarios",
    response_model=list[UserResponse],
    status_code=200,
    responses=error_responses(401, 403),
)
def list_users(
    admin: User = Depends(require_admin),
    use_case: ListUsers = Depends(get_list_users),
) -> list[UserResponse]:
    return [_user_response(u) for u in use_case.execute()]


@router.get(
    "/users/{user_id}",
    summary="Consultar un usuario",
    response_model=UserResponse,
    status_code=200,
    responses=error_responses(401, 403, 404),
)
def get_user(
    user_id: UserId,
    admin: User = Depends(require_admin),
    use_case: GetUser = Depends(get_get_user),
) -> UserResponse:
    return _user_response(use_case.execute(user_id))


@router.patch(
    "/users/{user_id}/status",
    summary="Cambiar el estado de un usuario",
    response_model=UserResponse,
    status_code=200,
    responses=error_responses(400, 401, 403, 404, 422),
)
def change_status(
    user_id: UserId,
    body: UserStatusRequest,
    admin: User = Depends(require_admin),
    use_case: ChangeUserStatus = Depends(get_change_user_status),
) -> UserResponse:
    user = use_case.execute(admin, user_id, body.is_active)
    return _user_response(user)
