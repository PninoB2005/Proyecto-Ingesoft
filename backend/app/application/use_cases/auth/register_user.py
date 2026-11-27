"""Caso_de_Uso RegisterUser: registro de un Usuario (Req 18).

Valida la contraseña antes de calcular su hash (Req 18.5, defensa en
profundidad frente al esquema), el Correo_Electrónico y el nombre (Req 18.6),
y rechaza un Correo_Electrónico ya registrado con ``ConflictError``
(Req 18.7, 3.1). El Usuario se crea con Rol ``USER`` (Req 18.3) y se confirma
con ``UnitOfWork.commit()`` (DT5). Este Caso_de_Uso no emite Tokens_de_Acceso
(Req 18.8).

Este módulo solo importa la biblioteca estándar, ``app.domain`` y
``app.application`` (Req 39.3).
"""

from app.application.dto import RegisterUserCommand
from app.application.exceptions import ConflictError
from app.application.ports import PasswordHasher, UnitOfWork
from app.domain.entities.user import User
from app.domain.repositories.user_repository import UserRepository
from app.domain.value_objects.email import Email
from app.domain.value_objects.enums import Role
from app.domain.value_objects.password_policy import validate_password_length

_EMAIL_TAKEN = "El correo electrónico ya está registrado."


class RegisterUser:
    """Registra un Usuario nuevo con Rol ``USER`` (Req 18.1, 18.3)."""

    def __init__(
        self, users: UserRepository, hasher: PasswordHasher, uow: UnitOfWork
    ) -> None:
        self._users = users
        self._hasher = hasher
        self._uow = uow

    def execute(self, cmd: RegisterUserCommand) -> User:
        """Crea, persiste y confirma el Usuario; lo devuelve con ``id``.

        Lanza ``PasswordPolicyError``, ``EmailError`` o ``UserNameError`` si
        los datos incumplen las reglas del Dominio (Req 18.5, 18.6), y
        ``ConflictError`` si el Correo_Electrónico normalizado ya pertenece a
        un Usuario (Req 18.7, 3.1). Un ``ConflictError`` de ``add`` por una
        condición de carrera se propaga sin confirmar (Req 3.3).
        """
        validate_password_length(cmd.password)
        email = Email.create(cmd.email)
        name = User.normalize_name(cmd.name)
        if self._users.get_by_email(email) is not None:
            raise ConflictError(_EMAIL_TAKEN)
        password_hash = self._hasher.hash(cmd.password)
        user = User.create(
            name=name, email=email, password_hash=password_hash, role=Role.USER
        )
        created = self._users.add(user)
        self._uow.commit()
        return created
