"""Caso_de_Uso GetUser: Datos_de_Cuenta de un Usuario para un ADMIN (Req 36.3).

Si el Identificador no corresponde a ningún Usuario, lanza ``NotFoundError``
(Req 36.7). La restricción al Rol ``ADMIN`` corresponde a la API (Req 36.1).

Este módulo solo usa la biblioteca estándar, ``app.domain`` y
``app.application`` (Req 39.3).
"""

from app.application.exceptions import NotFoundError
from app.domain.entities.user import User
from app.domain.repositories.user_repository import UserRepository

USER_NOT_FOUND_MESSAGE = "El usuario solicitado no existe."


class GetUser:
    """Busca un Usuario por su Identificador (Req 36.3, 36.7)."""

    def __init__(self, users: UserRepository) -> None:
        self._users = users

    def execute(self, user_id: int) -> User:
        """Devuelve el Usuario ``user_id`` o lanza ``NotFoundError`` si no existe."""
        user = self._users.get_by_id(user_id)
        if user is None:
            raise NotFoundError(USER_NOT_FOUND_MESSAGE)
        return user
