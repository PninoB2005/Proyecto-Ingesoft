"""Caso_de_Uso AuthenticateToken: Usuario_Autenticado de un token (Req 21, D6).

Decodifica el Token_de_Acceso (Req 21.4, 21.5), lee el Usuario en la misma
solicitud para usar su Rol y su Estado_Activo actuales (Req 21.7, 4.8) y
rechaza un Usuario inexistente con ``TokenError`` (Req 21.6) y uno inactivo
con ``INACTIVE_USER`` (Req 4.7).

Este módulo solo importa la biblioteca estándar, ``app.domain`` y
``app.application`` (Req 39.3).
"""

from app.application.exceptions import AuthenticationError, AuthFailure, TokenError
from app.application.ports import TokenService
from app.domain.entities.user import User
from app.domain.repositories.user_repository import UserRepository


class AuthenticateToken:
    """Resuelve el Usuario_Autenticado a partir de un Token_de_Acceso."""

    def __init__(self, users: UserRepository, tokens: TokenService) -> None:
        self._users = users
        self._tokens = tokens

    def execute(self, token: str) -> User:
        """Devuelve el Usuario activo dueño de ``token``.

        Lanza ``TokenError`` si el token es inválido o expirado (lo propaga
        ``decode``) o si su Usuario no existe, y
        ``AuthenticationError(INACTIVE_USER)`` si la cuenta está desactivada.
        """
        user_id = self._tokens.decode(token)
        user = self._users.get_by_id(user_id)
        if user is None:
            raise TokenError()
        if not user.is_active:
            raise AuthenticationError(AuthFailure.INACTIVE_USER)
        return user
