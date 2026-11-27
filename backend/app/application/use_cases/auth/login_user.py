"""Caso_de_Uso LoginUser: inicio de sesión (Req 20, D6, DT12).

Normaliza el Correo_Electrónico (Req 20.3) y verifica la contraseña. Un
Correo_Electrónico inválido o inexistente y una contraseña incorrecta
producen el mismo ``AuthenticationError(INVALID_CREDENTIALS)`` con el mismo
``message`` (Req 20.4, 20.5). En los dos primeros casos la contraseña se
verifica contra ``dummy_hash`` para igualar el tiempo de respuesta (DT12).
La contraseña se comprueba antes del Estado_Activo: solo con la contraseña
correcta un Usuario inactivo recibe ``INACTIVE_USER`` (Req 4.6, D6).

Este módulo solo importa la biblioteca estándar, ``app.domain`` y
``app.application`` (Req 39.3).
"""

from app.application.dto import LoginCommand, TokenResult
from app.application.exceptions import AuthenticationError, AuthFailure
from app.application.ports import PasswordHasher, TokenService
from app.domain.exceptions.errors import EmailError
from app.domain.repositories.user_repository import UserRepository
from app.domain.value_objects.email import Email


class LoginUser:
    """Emite un Token_de_Acceso para credenciales válidas (Req 20.2, 18.8)."""

    def __init__(
        self,
        users: UserRepository,
        hasher: PasswordHasher,
        tokens: TokenService,
        dummy_hash: str,
    ) -> None:
        self._users = users
        self._hasher = hasher
        self._tokens = tokens
        self._dummy_hash = dummy_hash

    def execute(self, cmd: LoginCommand) -> TokenResult:
        """Devuelve el ``TokenResult`` del Usuario o lanza ``AuthenticationError``.

        ``INVALID_CREDENTIALS`` si el Correo_Electrónico es inválido o no
        existe, o si la contraseña es incorrecta; ``INACTIVE_USER`` si la
        contraseña es correcta y la cuenta está desactivada.
        """
        try:
            email = Email.create(cmd.email)
        except EmailError:
            email = None
        user = None if email is None else self._users.get_by_email(email)
        if user is None:
            self._hasher.verify(cmd.password, self._dummy_hash)
            raise AuthenticationError(AuthFailure.INVALID_CREDENTIALS)
        if not self._hasher.verify(cmd.password, user.password_hash):
            raise AuthenticationError(AuthFailure.INVALID_CREDENTIALS)
        if not user.is_active:
            raise AuthenticationError(AuthFailure.INACTIVE_USER)
        return TokenResult(access_token=self._tokens.issue(user.id))
