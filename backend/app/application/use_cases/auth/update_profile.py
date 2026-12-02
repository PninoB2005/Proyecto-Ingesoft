"""Caso_de_Uso UpdateProfile: el Usuario edita su propio nombre y correo.

Solo modifica los campos presentes en el comando (``None`` significa "no
cambiar"). El nombre y el Correo_Electrónico se validan en el Dominio con los
mutadores de ``User``. Cambiar a un Correo_Electrónico que ya pertenece a otro
Usuario produce ``ConflictError`` (Req 3.1); conservar el propio correo no es
conflicto. Los cambios se confirman con ``UnitOfWork.commit()`` (DT5).

Este módulo solo importa la biblioteca estándar, ``app.domain`` y
``app.application`` (Req 39.3).
"""

from app.application.dto import UpdateProfileCommand
from app.application.exceptions import ConflictError
from app.application.ports import UnitOfWork
from app.domain.entities.user import User
from app.domain.repositories.user_repository import UserRepository
from app.domain.value_objects.email import Email

_EMAIL_TAKEN = "El correo electrónico ya está registrado."


class UpdateProfile:
    """Actualiza los Datos_de_Cuenta editables del propio Usuario."""

    def __init__(self, users: UserRepository, uow: UnitOfWork) -> None:
        self._users = users
        self._uow = uow

    def execute(self, actor: User, cmd: UpdateProfileCommand) -> User:
        """Aplica los cambios a ``actor`` y devuelve el Usuario actualizado.

        Lanza ``UserNameError`` o ``EmailError`` si un valor es inválido y
        ``ConflictError`` si el nuevo Correo_Electrónico pertenece a otro
        Usuario. Si no cambia ningún campo, persiste el Usuario sin cambios.
        """
        if cmd.name is not None:
            actor.rename(cmd.name)
        if cmd.email is not None:
            email = Email.create(cmd.email)
            existing = self._users.get_by_email(email)
            if existing is not None and existing.id != actor.id:
                raise ConflictError(_EMAIL_TAKEN)
            actor.change_email(email)
        updated = self._users.update(actor)
        self._uow.commit()
        return updated
