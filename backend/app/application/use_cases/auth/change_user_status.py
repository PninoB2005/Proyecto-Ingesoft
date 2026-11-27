"""Caso_de_Uso ChangeUserStatus: activar o desactivar un Usuario (Req 4, 36.5).

Orden de las comprobaciones:

1. Si el Usuario objetivo no existe, lanza ``NotFoundError`` (Req 4.4, 36.7).
2. Si el objetivo es el propio ADMIN solicitante, lanza ``DomainError`` sin
   llamar a ``update`` ni a ``commit``, sea cual sea el ``is_active`` pedido
   (Req 4.3, D6): un ADMIN no puede cambiar el Estado_Activo de su cuenta.
3. Si no, aplica ``set_active`` (único cambio, Req 4.1), persiste con
   ``update`` y confirma con ``commit``. Pedir el Estado_Activo que el Usuario
   ya tiene termina con éxito y lo deja idéntico (Req 4.2).

La restricción al Rol ``ADMIN`` corresponde a la API (Req 5.1, 36.1).

Este módulo solo usa la biblioteca estándar, ``app.domain`` y
``app.application`` (Req 39.3).
"""

from app.application.exceptions import NotFoundError
from app.application.ports import UnitOfWork
from app.domain.entities.user import User
from app.domain.exceptions.errors import DomainError
from app.domain.repositories.user_repository import UserRepository

USER_NOT_FOUND_MESSAGE = "El usuario solicitado no existe."
SELF_STATUS_CHANGE_MESSAGE = (
    "Un administrador no puede cambiar el estado activo de su propia cuenta."
)


class ChangeUserStatus:
    """Cambia el Estado_Activo de otro Usuario (Req 4.1 a 4.4, 36.5)."""

    def __init__(self, users: UserRepository, uow: UnitOfWork) -> None:
        self._users = users
        self._uow = uow

    def execute(self, actor: User, target_id: int, is_active: bool) -> User:
        """Aplica ``is_active`` al Usuario ``target_id`` y lo devuelve actualizado.

        Lanza ``NotFoundError`` si ``target_id`` no existe y ``DomainError``
        si ``target_id`` es el Identificador de ``actor`` o si ``is_active``
        no es un ``bool``; en esos casos no llama a ``update`` ni a ``commit``.
        """
        target = self._users.get_by_id(target_id)
        if target is None:
            raise NotFoundError(USER_NOT_FOUND_MESSAGE)
        if target_id == actor.id:
            raise DomainError(SELF_STATUS_CHANGE_MESSAGE)
        target.set_active(is_active)
        updated = self._users.update(target)
        self._uow.commit()
        return updated
