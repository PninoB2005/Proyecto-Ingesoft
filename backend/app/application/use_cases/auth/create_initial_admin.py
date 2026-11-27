"""Caso_de_Uso CreateInitialAdmin: administrador inicial (Req 25, 5.3).

Lo usa solo la Utilidad_de_Inicialización (``app.cli.init_data``), único
medio para crear Usuarios con Rol ``ADMIN`` (Req 5.3).

Pasos:

1. Valida, antes de consultar el Repositorio y en este orden, la longitud de
   la contraseña (``PasswordPolicyError``), el Correo_Electrónico
   (``EmailError``) y el nombre (``UserNameError``) (Req 25.3). Así la
   Utilidad_de_Inicialización nombra la variable inválida (Req 25.4).
2. Si ya existe un Usuario con el Correo_Electrónico normalizado, lo conserva
   sin cambios, aunque no sea ``ADMIN`` o esté inactivo, y devuelve ``False``
   sin llamar a ``add`` ni a ``commit`` (Req 25.5, 25.7).
3. Si no, crea un Usuario ``ADMIN`` activo con el Hash_de_Contraseña de la
   contraseña (Req 25.2), lo persiste con ``add``, confirma con ``commit`` y
   devuelve ``True``.

Ningún mensaje incluye la contraseña (Req 25.8).

Este módulo solo usa la biblioteca estándar, ``app.domain`` y
``app.application`` (Req 39.3).
"""

from app.application.ports import PasswordHasher, UnitOfWork
from app.domain.entities.user import User
from app.domain.repositories.user_repository import UserRepository
from app.domain.value_objects.email import Email
from app.domain.value_objects.enums import Role
from app.domain.value_objects.password_policy import validate_password_length


class CreateInitialAdmin:
    """Crea el administrador inicial si su Correo_Electrónico no existe (Req 25)."""

    def __init__(
        self, users: UserRepository, hasher: PasswordHasher, uow: UnitOfWork
    ) -> None:
        self._users = users
        self._hasher = hasher
        self._uow = uow

    def execute(self, name: str, email: str, password: str) -> bool:
        """Devuelve ``True`` si creó el administrador y ``False`` si lo conservó.

        Lanza ``PasswordPolicyError``, ``EmailError`` o ``UserNameError``
        antes de consultar el Repositorio si el valor correspondiente es
        inválido (Req 25.3).
        """
        validate_password_length(password)
        normalized_email = Email.create(email)
        normalized_name = User.normalize_name(name)

        if self._users.get_by_email(normalized_email) is not None:
            return False

        admin = User.create(
            name=normalized_name,
            email=normalized_email,
            password_hash=self._hasher.hash(password),
            role=Role.ADMIN,
        )
        self._users.add(admin)
        self._uow.commit()
        return True
