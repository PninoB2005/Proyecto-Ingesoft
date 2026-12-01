"""Repositorio SQLAlchemy de Usuarios (Req 40.2, 41.1).

Implementa ``UserRepository`` sobre la ``Session`` de la solicitud. Las
consultas usan ``select()`` de SQLAlchemy 2.0 (Req 41.1); ``add`` y ``update``
hacen ``flush`` sin ``commit`` (DT5). Un Identificador fuera de rango devuelve
``None`` sin consultar (DT13). Una violación de unicidad del
Correo_Electrónico se traduce a ``ConflictError`` como defensa en profundidad
(Req 3.3).
"""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.application.exceptions import ConflictError
from app.domain.entities.user import User
from app.domain.value_objects.email import Email
from app.infrastructure.models.user import UserModel
from app.infrastructure.repositories.ids import is_valid_db_id
from app.infrastructure.repositories.mappers import user_to_entity, user_to_model

_EMAIL_CONFLICT = "Ya existe un usuario con ese correo electrónico."


class SqlAlchemyUserRepository:
    """Persistencia de Usuarios en la Base_de_Datos."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, user: User) -> User:
        """Persiste un Usuario nuevo con ``flush`` (DT5, Req 3.3)."""
        model = user_to_model(user)
        self._session.add(model)
        try:
            self._session.flush()
        except IntegrityError:
            raise ConflictError(_EMAIL_CONFLICT) from None
        return user_to_entity(model)

    def get_by_id(self, user_id: int) -> User | None:
        """Devuelve el Usuario con ese Identificador o ``None`` (DT13)."""
        if not is_valid_db_id(user_id):
            return None
        model = self._session.get(UserModel, user_id)
        return None if model is None else user_to_entity(model)

    def get_by_email(self, email: Email) -> User | None:
        """Devuelve el Usuario con ese Correo_Electrónico normalizado o ``None``."""
        stmt = select(UserModel).where(UserModel.email == email.value)
        model = self._session.scalars(stmt).first()
        return None if model is None else user_to_entity(model)

    def list_all(self) -> list[User]:
        """Devuelve todos los Usuarios por ``id`` ascendente (Req 36.2)."""
        stmt = select(UserModel).order_by(UserModel.id.asc())
        return [user_to_entity(model) for model in self._session.scalars(stmt)]

    def update(self, user: User) -> User:
        """Persiste los cambios de un Usuario con ``flush`` (DT5, Req 1.7)."""
        model = self._session.get(UserModel, user.id)
        if model is None:
            raise ConflictError("El usuario que se intenta actualizar no existe.")
        user_to_model(user, model)
        try:
            self._session.flush()
        except IntegrityError:
            raise ConflictError(_EMAIL_CONFLICT) from None
        return user_to_entity(model)
