"""Router de autenticación (Req 18, 20, 22.6)."""

from fastapi import APIRouter, Depends

from app.application.dto import (
    ChangePasswordCommand,
    LoginCommand,
    RegisterUserCommand,
    UpdateProfileCommand,
)
from app.application.use_cases.auth.change_password import ChangePassword
from app.application.use_cases.auth.login_user import LoginUser
from app.application.use_cases.auth.register_user import RegisterUser
from app.application.use_cases.auth.update_profile import UpdateProfile
from app.domain.entities.user import User
from app.presentation.api.dependencies.auth import get_current_user
from app.presentation.api.dependencies.use_cases import (
    get_change_password,
    get_login_user,
    get_register_user,
    get_update_profile,
)
from app.presentation.api.openapi import error_responses
from app.presentation.api.routing import AppRoute
from app.presentation.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UpdateProfileRequest,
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


@router.patch(
    "/me",
    summary="Actualizar el perfil propio",
    response_model=UserResponse,
    status_code=200,
    responses=error_responses(400, 401, 409, 422),
)
def update_me(
    body: UpdateProfileRequest,
    user: User = Depends(get_current_user),
    use_case: UpdateProfile = Depends(get_update_profile),
) -> UserResponse:
    updated = use_case.execute(
        user, UpdateProfileCommand(name=body.name, email=body.email)
    )
    return _user_response(updated)


@router.patch(
    "/me/password",
    summary="Cambiar la contraseña propia",
    response_model=UserResponse,
    status_code=200,
    responses=error_responses(400, 401, 422),
)
def change_my_password(
    body: ChangePasswordRequest,
    user: User = Depends(get_current_user),
    use_case: ChangePassword = Depends(get_change_password),
) -> UserResponse:
    updated = use_case.execute(
        user,
        ChangePasswordCommand(
            current_password=body.current_password, new_password=body.new_password
        ),
    )
    return _user_response(updated)
