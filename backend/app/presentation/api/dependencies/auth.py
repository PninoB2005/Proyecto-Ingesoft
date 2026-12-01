"""Autenticación y autorización por Rol (DT6, Req 22)."""

from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.application.exceptions import AuthenticationError, AuthFailure, AuthorizationError
from app.application.use_cases.auth.authenticate_token import AuthenticateToken
from app.domain.entities.user import User
from app.domain.value_objects.enums import Role
from app.presentation.api.dependencies.use_cases import get_authenticate_token

bearer = HTTPBearer(auto_error=False, bearerFormat="JWT")


def get_current_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(bearer)
    ] = None,
    use_case: AuthenticateToken = Depends(get_authenticate_token),
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AuthenticationError(AuthFailure.NOT_AUTHENTICATED)
    return use_case.execute(credentials.credentials)


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != Role.ADMIN:
        raise AuthorizationError()
    return user
