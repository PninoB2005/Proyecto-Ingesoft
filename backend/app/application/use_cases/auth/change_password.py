"""Caso_de_Uso ChangePassword: el Usuario cambia su propia contraseña.

Verifica la contraseña actual contra el Hash_de_Contraseña vigente (Req 19.4,
19.5). Si no coincide, lanza ``AuthenticationError(INVALID_CREDENTIALS)`` sin
tocar la Base_de_Datos. La nueva contraseña se valida con la política de
longitud (Req 18.5) antes de calcular su hash; luego se persiste y se confirma
con ``UnitOfWork.commit()`` (DT5). Los mensajes de error nunca incluyen la
contraseña (Req 25.8, 38.7).

Este módulo solo importa la biblioteca estándar, ``app.domain`` y
``app.application`` (Req 39.3).
"""

from app.application.dto import ChangePasswordCommand
from app.application.exceptions import AuthenticationError, AuthFailure
from app.application.ports import PasswordHasher, UnitOfWork
from app.domain.entities.user import User
from app.domain.repositories.user_repository import UserRepository
from app.domain.value_objects.password_policy import validate_password_length


class ChangePassword:
    """Cambia el Hash_de_Contraseña del propio Usuario."""

    def __init__(
        self, users: UserRepository, hasher: PasswordHasher, uow: UnitOfWork
    ) -> None:
        self._users = users
        self._hasher = hasher
        self._uow = uow

    def execute(self, actor: User, cmd: ChangePasswordCommand) -> User:
        """Reemplaza la contraseña de ``actor`` y devuelve el Usuario actualizado.

        Lanza ``AuthenticationError(INVALID_CREDENTIALS)`` si
        ``current_password`` no coincide y ``PasswordPolicyError`` si
        ``new_password`` no cumple la longitud exigida; en ambos casos no
        llama a ``update`` ni a ``commit``.
        """
        if not self._hasher.verify(cmd.current_password, actor.password_hash):
            raise AuthenticationError(AuthFailure.INVALID_CREDENTIALS)
        validate_password_length(cmd.new_password)
        actor.set_password_hash(self._hasher.hash(cmd.new_password))
        updated = self._users.update(actor)
        self._uow.commit()
        return updated
