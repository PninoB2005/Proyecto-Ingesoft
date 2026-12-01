"""Router de autenticación (Req 18, 20, 22.6)."""

from fastapi import APIRouter, Depends

from app.application.dto import LoginCommand, RegisterUserCommand
from app.application.use_cases.auth.login_user import LoginUser
from app.application.use_cases.auth.register_user import RegisterUser
from app.domain.entities.user import User
from app.presentation.api.dependencies.auth import get_current_user
from app.presentation.api.dependencies.use_cases import get_login_user, get_register_user
from app.presentation.api.openapi import error_responses
from app.presentation.api.routing import AppRoute
from app.presentation.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
)
from app.presentation.schemas.users import UserResponse

router = APIRouter(prefix="/auth", tags=["auth"], route_class=AppRoute)


def _user_response(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        name=user.name,
        email=user.email.value,
        role=user.role,
        is_active=user.is_active,
        created_at=user.created_at,
    )


@router.post(
    "/register",
    summary="Registrar un usuario",
    response_model=UserResponse,
    status_code=201,
    responses=error_responses(409, 422),
)
def register(
    body: RegisterRequest,
    use_case: RegisterUser = Depends(get_register_user),
) -> UserResponse:
    user = use_case.execute(
        RegisterUserCommand(name=body.name, email=body.email, password=body.password)
    )
    return _user_response(user)


@router.post(
    "/login",
    summary="Iniciar sesión",
    response_model=TokenResponse,
    status_code=200,
    responses=error_responses(401, 422),
)
def login(
    body: LoginRequest,
    use_case: LoginUser = Depends(get_login_user),
) -> TokenResponse:
    result = use_case.execute(LoginCommand(email=body.email, password=body.password))
    return TokenResponse(
        access_token=result.access_token, token_type=result.token_type
    )


@router.get(
    "/me",
    summary="Usuario autenticado",
    response_model=UserResponse,
    status_code=200,
    responses=error_responses(401),
)
def me(user: User = Depends(get_current_user)) -> UserResponse:
    return _user_response(user)
